import argparse
import json

from .usage import load, prices, summary


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Estimate total token spend from JSONL"
    )
    parser.add_argument("log")
    parser.add_argument("--pricing")
    args = parser.parse_args(argv)
    try:
        table = prices(args.pricing)
        print(json.dumps(summary(load(args.log, table), table), indent=2))
    except (ValueError, OSError, OverflowError) as exc:
        parser.error(str(exc))
