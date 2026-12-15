"""Downloads map tiles with the app's own user agent and reports each result.

libshumate's `TileDownloader` always sends `libshumate/<version>` and
ignores `Shumate.set_user_agent` (checked in libshumate 1.7.0), but the
OSM tile usage policy asks for a user agent that names the app. This
class does what libshumate's downloader does (tiles in a `FileCache`,
valid for 7 days, then asked again with the stored ETag or date, at most
two connections) with a `Soup.Session` that sends `taberna.USER_AGENT`.
"""

from email.utils import formatdate

import gi

gi.require_version("Shumate", "1.0")
gi.require_version("Soup", "3.0")
from gi.repository import Gio, GLib, GObject, Shumate, Soup  # noqa: E402

from taberna import USER_AGENT  # noqa: E402

MAX_CONNECTIONS = 2  # the tile usage policy's limit
CACHE_LIMIT = 100 * 1000 * 1000  # bytes
FRESH_FOR = 7 * GLib.TIME_SPAN_DAY


class TileDownloader(Shumate.DataSource):
    __gtype_name__ = "TabernaTileDownloader"

    @GObject.Signal(arg_types=(bool,))
    def tile_result(self, ok: bool) -> None:
        """The server answered (True) or a tile could not be loaded (False).

        Tiles from the cache are not reported: they say nothing about
        whether the server can be reached.
        """

    def __init__(self, url: str, cache_dir: str | None = None) -> None:
        super().__init__()
        self._url = url
        # Per URL, so that tiles of another server never mix into the OSM ones.
        cache_key = "".join(c if c.isalnum() else "_" for c in url)
        self._session = Soup.Session(
            user_agent=USER_AGENT, max_conns=MAX_CONNECTIONS, max_conns_per_host=MAX_CONNECTIONS
        )
        self._cache = Shumate.FileCache.new_full(CACHE_LIMIT, cache_key, cache_dir)

    def do_start_request(self, x, y, zoom, cancellable):
        request = Shumate.DataSourceRequest.new(x, y, zoom)
        self._cache.get_tile_async(x, y, zoom, cancellable, self._on_cache, (request, cancellable))
        return request

    def _on_cache(self, cache, result, args) -> None:
        request, cancellable = args
        try:
            data, etag, modified = cache.get_tile_finish(result)
        except GLib.Error:
            data = etag = modified = None
        if data is not None:
            fresh = GLib.DateTime.new_now_utc().difference(modified) < FRESH_FOR
            request.emit_data(data, fresh)
            if fresh:
                return
        self._fetch(request, cancellable, etag, modified)

    def _fetch(self, request, cancellable, etag, modified) -> None:
        x, y, z = request.props.x, request.props.y, request.props.zoom_level
        uri = self._url.replace("{x}", str(x)).replace("{y}", str(y)).replace("{z}", str(z))
        try:
            message = Soup.Message.new("GET", uri)
        except TypeError:  # PyGObject's way to say "not a valid http(s) URI"
            self._fail(request, f"The tile URL {uri} is not valid")
            return
        headers = message.get_request_headers()
        # The ETag alone when there is one: OSM servers send the current time as modified date.
        if etag:
            headers.append("If-None-Match", etag)
        elif modified is not None:
            headers.append("If-Modified-Since", formatdate(modified.to_unix(), usegmt=True))
        self._session.send_and_read_async(
            message, GLib.PRIORITY_DEFAULT, cancellable, self._on_response, (request, message)
        )

    def _on_response(self, session, result, args) -> None:
        request, message = args
        try:
            body = session.send_and_read_finish(result)
        except GLib.Error as error:
            self._fail(request, error)
            return
        status = message.get_status()
        x, y, z = request.props.x, request.props.y, request.props.zoom_level
        if status == Soup.Status.NOT_MODIFIED:
            self._cache.mark_up_to_date(x, y, z)
            request.complete()
            self.emit("tile-result", True)
        elif 200 <= status < 300:
            request.emit_data(body, True)
            etag = message.get_response_headers().get_one("ETag")
            self._cache.store_tile_async(x, y, z, body, etag, None, None, None)
            self.emit("tile-result", True)
        else:
            self._fail(request, f"Unable to download tile: HTTP {message.get_reason_phrase()}")

    def _fail(self, request, reason) -> None:
        """A failed download is no failure when a (stale) tile was already shown."""
        if request.props.data is not None:
            request.complete()
            return
        if isinstance(reason, GLib.Error):
            error = reason
        else:
            error = GLib.Error.new_literal(Gio.io_error_quark(), reason, Gio.IOErrorEnum.FAILED)
        request.emit_error(error)
        if not error.matches(Gio.io_error_quark(), Gio.IOErrorEnum.CANCELLED):
            self.emit("tile-result", False)  # cancelled: the map moved on
