"""Entry point: python3 -m taberna."""

import sys

from taberna.application import Application


def main() -> int:
    return Application().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
