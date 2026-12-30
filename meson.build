project('taberna',
  version: '0.3.0',
  meson_version: '>= 1.0',
  license: 'AGPL-3.0-or-later',
)

base_id = 'de.nexumia.Taberna'
# Nightly app next to the stable one (phosh-toolkit docs/flatpak-workflow.md,
# "Release channels"): the workflow builds it with -Dprofile=development.
nightly = get_option('profile') == 'development'
app_id = nightly ? base_id + '.Devel' : base_id

python = import('python').find_installation('python3')
pythondir = python.get_install_dir()

python.install_sources(
  'src/taberna/__init__.py',
  'src/taberna/__main__.py',
  'src/taberna/application.py',
  'src/taberna/fetch.py',
  'src/taberna/window.py',
  subdir: 'taberna',
)
python.install_sources(
  'src/taberna/map/__init__.py',
  'src/taberna/map/downloader.py',
  'src/taberna/map/fit.py',
  'src/taberna/map/locate.py',
  'src/taberna/map/own_marker.py',
  'src/taberna/map/pins.py',
  'src/taberna/map/state.py',
  'src/taberna/map/tile_loading.py',
  'src/taberna/map/tiles.py',
  'src/taberna/map/view.py',
  subdir: 'taberna/map',
)
python.install_sources(
  'src/taberna/ui/__init__.py',
  'src/taberna/ui/about.py',
  'src/taberna/ui/attribution.py',
  'src/taberna/ui/favourite_button.py',
  'src/taberna/ui/favourite_places.py',
  'src/taberna/ui/favourites_page.py',
  'src/taberna/ui/filters.py',
  'src/taberna/ui/hints.py',
  'src/taberna/ui/key_request.py',
  'src/taberna/ui/main_page.py',
  'src/taberna/ui/minute_check.py',
  'src/taberna/ui/osm_details.py',
  'src/taberna/ui/place_page.py',
  'src/taberna/ui/place_search.py',
  'src/taberna/ui/preferences.py',
  'src/taberna/ui/price_buttons.py',
  'src/taberna/ui/provider_key.py',
  'src/taberna/ui/provider_links.py',
  'src/taberna/ui/result_groups.py',
  'src/taberna/ui/result_panel.py',
  'src/taberna/ui/result_row.py',
  'src/taberna/ui/results.py',
  'src/taberna/ui/search_errors.py',
  subdir: 'taberna/ui',
)
python.install_sources(
  'src/taberna/places/__init__.py',
  'src/taberna/places/distance.py',
  'src/taberna/places/geo_uri.py',
  'src/taberna/places/fake.py',
  'src/taberna/places/fake-overpass.json',
  'src/taberna/places/fake-places.json',
  'src/taberna/places/fake-places-2.json',
  'src/taberna/places/google.py',
  'src/taberna/places/google_maps_url.py',
  'src/taberna/places/matching.py',
  'src/taberna/places/nominatim.py',
  'src/taberna/places/opening_hours.py',
  'src/taberna/places/overpass.py',
  'src/taberna/places/pacing.py',
  'src/taberna/places/place.py',
  'src/taberna/places/provider.py',
  'src/taberna/places/registry.py',
  'src/taberna/places/search.py',
  subdir: 'taberna/places',
)
python.install_sources(
  'src/taberna/store/__init__.py',
  'src/taberna/store/favourites.py',
  'src/taberna/store/keys.py',
  'src/taberna/store/settings.py',
  'src/taberna/store/usage.py',
  subdir: 'taberna/store',
)
python.install_sources(
  'src/taberna/rating/__init__.py',
  'src/taberna/rating/bayes.py',
  'src/taberna/rating/combined.py',
  'src/taberna/rating/filters.py',
  'src/taberna/rating/hints.py',
  'src/taberna/rating/merged.py',
  'src/taberna/rating/shares.py',
  subdir: 'taberna/rating',
)

config = configuration_data()
config.set('APP_ID', app_id)
config.set('BUILD_LABEL', get_option('build_label'))
configure_file(
  input: 'src/taberna/config.py.in',
  output: 'config.py',
  configuration: config,
  install: true,
  install_dir: pythondir / 'taberna',
)

install_data('data/taberna.in',
  install_dir: get_option('bindir'),
  rename: 'taberna',
  install_mode: 'rwxr-xr-x',
)
install_data('data/style.css', install_dir: get_option('datadir') / base_id)

if nightly
  # The stable files in data/ stay the only source; the nightly app gets
  # its own id and the name "Good Places (Nightly)".
  sed = find_program('sed')
  variant = [sed, '-e', 's/' + base_id + '/' + app_id + '/g',
             '-e', 's/^Name=Good Places$/Name=Good Places (Nightly)/',
             '-e', 's|<name>Good Places</name>|<name>Good Places (Nightly)</name>|',
             '@INPUT@']
  desktop = configure_file(input: 'data' / base_id + '.desktop',
    output: app_id + '.desktop', command: variant, capture: true)
  metainfo = configure_file(input: 'data' / base_id + '.metainfo.xml',
    output: app_id + '.metainfo.xml', command: variant, capture: true)
else
  desktop = files('data' / base_id + '.desktop')
  metainfo = files('data' / base_id + '.metainfo.xml')
endif
install_data(desktop, install_dir: get_option('datadir') / 'applications')
install_data(metainfo, install_dir: get_option('datadir') / 'metainfo')
install_data('data' / base_id + '.svg',
  install_dir: get_option('datadir') / 'icons/hicolor/scalable/apps',
  rename: app_id + '.svg')
install_data('LICENSES/AGPL-3.0-or-later.txt',
  install_dir: get_option('datadir') / 'licenses' / app_id / 'taberna')
