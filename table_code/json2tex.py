import json
from pathlib import Path
import statistics

LATEX_REPLACEMENTS = {
    "\\": r"\textbackslash{}",
    "&": r"\&",
    "%": r"\%",
    "$": r"\$",
    "#": r"\#",
    "_": r"\_",
    "{": r"\{",
    "}": r"\}",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}


def escape_tex(text: object) -> str:
  """Escapes special LaTeX characters in strings."""
  if text is None:
    return ""
  return "".join(LATEX_REPLACEMENTS.get(c, c) for c in str(text))


def to_comparable_number(val: object) -> float | None:
  """Converts ints, floats, and HH:MM:SS / MM:SS strings to float."""
  if val is None or isinstance(val, bool):
    return None
  if isinstance(val, (int, float)):
    return float(val)

  s = str(val).strip()
  if ":" in s and not any(c.isalpha() for c in s):
    parts = s.split(":")
    try:
      nums = [float(p) for p in parts]
      if len(nums) == 3:
        return nums[0] * 3600 + nums[1] * 60 + nums[2]
      if len(nums) == 2:
        return nums[0] * 60 + nums[1]
    except ValueError:
      return None

  try:
    return float(s)
  except ValueError:
    return None


import statistics


def compute_iqr_bounds(
    numbers: list[float], factor: float = 1.5
) -> tuple[float, float] | None:
  """Computes Tukey outlier fences using Wikipedia's IQR algorithm (median of lower/upper halves)."""
  n = len(numbers)
  if n < 4:
    return None

  sorted_nums = sorted(numbers)
  mid = n // 2

  lower_half = sorted_nums[:mid]
  # For odd n (e.g., n=19), exclude the median element at index `mid`
  upper_half = sorted_nums[mid + 1 :] if n % 2 == 1 else sorted_nums[mid:]

  q1 = statistics.median(lower_half)
  q3 = statistics.median(upper_half)
  iqr = q3 - q1

  if iqr == 0:
    return None

  return (q1 - factor * iqr, q3 + factor * iqr)


def format_cell(key: str, value: object, is_outlier: bool = False) -> str:
  """Formats cell values, stacking comma-separated parameters and marking outliers."""
  text = str(value) if value is not None else ""

  if key.lower() == "parameter" and "," in text:
    parts = [escape_tex(part.strip()) for part in text.split(",")]
    return r" \newline ".join(parts)

  escaped = escape_tex(text)
  if is_outlier:
    return f"\\textbf{{{escaped}*}}"
  return escaped


def _extract_rows(raw_data: object, rows_key: str = "experiments") -> list[dict]:
  """Extracts row dictionaries using the specified rows_key or fallback structures."""
  if isinstance(raw_data, list):
    return raw_data
  if isinstance(raw_data, dict):
    if isinstance(raw_data.get(rows_key), list):
      return raw_data[rows_key]
    return list(raw_data.values())
  raise ValueError("JSON root must be a list or an object.")


def convert_json_to_tex(
    json_filepath: str | Path,
    columns: list[str] | None = None,
    rows_key: str = "experiments",
    iqr_factor: float = 1.5,
) -> None:
  json_path = Path(json_filepath)
  tex_path = json_path.with_suffix(".tex")

  with open(json_path, "r", encoding="utf-8") as f:
    raw_data = json.load(f)

  rows = _extract_rows(raw_data, rows_key=rows_key)
  if not rows:
    raise ValueError("JSON data is empty.")

  keys = columns if columns is not None else list(rows[0].keys())[1:]

  # Pre-compute IQR outlier bounds per numeric column
  col_bounds: dict[str, tuple[float, float]] = {}
  for k in keys:
    if k.lower() == "parameter":
      continue
    nums = [
        num
        for row in rows
        if (num := to_comparable_number(row.get(k))) is not None
    ]
    bounds = compute_iqr_bounds(nums, factor=iqr_factor)
    if bounds is not None:
      col_bounds[k] = bounds

  with open(tex_path, "w", encoding="utf-8") as out:
    for row in rows:
      cells = []
      for k in keys:
        val = row.get(k)
        is_outlier = False
        if k in col_bounds:
          num = to_comparable_number(val)
          if num is not None:
            lower, upper = col_bounds[k]
            is_outlier = num < lower or num > upper
        cells.append(format_cell(k, val, is_outlier=is_outlier))

      out.write(" & ".join(cells) + " \\\\\n\\addlinespace\n")


if __name__ == "__main__":
  columns = [
      "experiment",
      "parameter",
      "no. symbols",
      "run time",
      "success rate",
      "learning slope",
  ]
  convert_json_to_tex(
    "table_code/experiments_summary.json",
    columns=columns,
    rows_key="experiments",
    iqr_factor=1.5,  # Adjusted from 1.5
)