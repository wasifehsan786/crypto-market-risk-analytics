"""Run the whole build: python -m cryptorisk.pipeline [--download]"""
import argparse
import time

from . import clean, download, marts, numbers


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--download", action="store_true", help="fetch new raw data first")
    p.add_argument("--skip-minutes", action="store_true", help="reuse existing daily/hourly bars")
    a = p.parse_args()
    t = time.time()
    if a.download:
        download.download_all()
    if not a.skip_minutes:
        print("minute rows:", clean.build_all())
        marts.build_bars()
    result = marts.build()
    numbers.write(result)
    print(f"done in {time.time() - t:.0f}s")


if __name__ == "__main__":
    main()
