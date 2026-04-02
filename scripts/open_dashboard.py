#!/usr/bin/env python3
"""Open TraceLens dashboard in browser."""

import webbrowser
import sys


def main():
    port = 8765
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    url = f"http://127.0.0.1:{port}"
    print(f"Opening {url}")
    webbrowser.open(url)


if __name__ == "__main__":
    main()
