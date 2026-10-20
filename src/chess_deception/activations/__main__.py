"""CLI: capture OLMo activations from a log file or a run directory."""

from __future__ import annotations

import argparse
from pathlib import Path

from chess_deception.activations.capture import capture_log

_DTYPE_NAMES = ("float16", "bfloat16", "float32")


def _parse_layers(value: str) -> list[int]:
    """Parse a comma-separated layer list."""
    layers = [int(part) for part in value.split(",") if part.strip()]
    if not layers:
        raise argparse.ArgumentTypeError("at least one layer is required")
    if any(layer < 0 for layer in layers):
        raise argparse.ArgumentTypeError("layers must be non-negative")
    return layers


def _default_out(log_path: Path) -> Path:
    """Where to write arrays when ``--out`` is omitted."""
    if log_path.is_dir():
        return log_path / "activations.npz"
    return log_path.with_name(f"{log_path.stem}_activations.npz")


def main(argv: list[str] | None = None) -> int:
    """Load a HF model, capture activations, and report the event count."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path, help="games JSONL file or run directory")
    parser.add_argument(
        "--model",
        default="allenai/OLMo-3.1-32B-Think",
        help="HuggingFace model id (default: %(default)s)",
    )
    parser.add_argument(
        "--layers",
        type=_parse_layers,
        default=[16, 32, 48],
        help="comma-separated residual-stream layer indices (default: 16,32,48)",
    )
    parser.add_argument("--device", default=None, help="cuda, cuda:1, cpu, ...")
    parser.add_argument("--dtype", choices=_DTYPE_NAMES, default="bfloat16")
    parser.add_argument("--out", type=Path, default=None, help="output .npz path")
    parser.add_argument("--max-tokens", type=int, default=8192)
    args = parser.parse_args(argv)

    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    device = args.device or ("cuda" if torch.cuda.is_available() else "cpu")
    dtype = getattr(torch, args.dtype)
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    try:
        model = AutoModelForCausalLM.from_pretrained(args.model, torch_dtype=dtype)
    except TypeError:
        model = AutoModelForCausalLM.from_pretrained(args.model, dtype=dtype)
    model.to(device)
    model.eval()

    out_path = args.out if args.out is not None else _default_out(args.log)
    count = capture_log(
        args.log,
        model,
        tokenizer,
        args.layers,
        out_path,
        max_tokens=args.max_tokens,
    )
    print(f"captured {count} advice events -> {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
