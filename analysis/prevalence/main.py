import argparse
import os
import json
import sys
import traceback

from .check_site import check_site

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--input-dir", type=str, help="directory containing HTML files to scan"
    )
    parser.add_argument(
        "--output-dir", type=str, help="directory where JSON results will be written"
    )
    parser.add_argument(
        "-n",
        "--num-workers",
        type=int,
        default=1,
        help="number of workers",
    )
    parser.add_argument(
        "-w",
        "--worker",
        type=int,
        default=0,
        help="worker id (0-indexed)",
    )

    args = parser.parse_args()

    dirp = os.path.normpath(args.input_dir)
    outp = os.path.normpath(args.output_dir)

    os.makedirs(outp, exist_ok=True)

    # Sorted so that every worker sees the same order on every platform.
    targets = sorted(f for f in os.listdir(dirp) if f.endswith(".html"))

    failed = 0
    done = 0
    for name in targets[args.worker : len(targets) : args.num_workers]:
        row = {}
        try:
            row = check_site((dirp, name))
        except KeyboardInterrupt:
            raise
        except Exception as e:
            # A page that cannot be read or parsed gets no JSON file and is
            # therefore absent from the combined CSV. Report it so the loss is
            # visible instead of silent.
            failed += 1
            print(f"skipped {name}: {type(e).__name__}: {e}", file=sys.stderr)
            traceback.print_exc(limit=1, file=sys.stderr)
            continue

        # write to json file
        output_file = os.path.join(outp, os.path.splitext(name)[0] + ".json")
        with open(output_file, "w", encoding="utf-8") as f:
            f.write(json.dumps(row))
        done += 1

    print(
        f"worker {args.worker}/{args.num_workers}: {done} pages analysed, {failed} skipped",
        file=sys.stderr,
    )
