"""Dependency-free Code 128 (B/C) encoder that returns an inline SVG."""

import re

# Bar/space patterns for symbol values 0-105 (ISO/IEC 15417)
_PATTERNS = (
	"11011001100", "11001101100", "11001100110", "10010011000", "10010001100", "10001001100",
	"10011001000", "10011000100", "10001100100", "11001001000", "11001000100", "11000100100",
	"10110011100", "10011011100", "10011001110", "10111001100", "10011101100", "10011100110",
	"11001110010", "11001011100", "11001001110", "11011100100", "11001110100", "11101101110",
	"11101001100", "11100101100", "11100100110", "11101100100", "11100110100", "11100110010",
	"11011011000", "11011000110", "11000110110", "10100011000", "10001011000", "10001000110",
	"10110001000", "10001101000", "10001100010", "11010001000", "11000101000", "11000100010",
	"10110111000", "10110001110", "10001101110", "10111011000", "10111000110", "10001110110",
	"11101110110", "11010001110", "11000101110", "11011101000", "11011100010", "11011101110",
	"11101011000", "11101000110", "11100010110", "11101101000", "11101100010", "11100011010",
	"11101111010", "11001000010", "11110001010", "10100110000", "10100001100", "10010110000",
	"10010000110", "10000101100", "10000100110", "10110010000", "10110000100", "10011010000",
	"10011000010", "10000110100", "10000110010", "11000010010", "11001010000", "11110111010",
	"11000010100", "10001111010", "10100111100", "10010111100", "10010011110", "10111100100",
	"10011110100", "10011110010", "11110100100", "11110010100", "11110010010", "11011011110",
	"11011110110", "11110110110", "10101111000", "10100011110", "10001011110", "10111101000",
	"10111100010", "11110101000", "11110100010", "10111011110", "10111101110", "11101011110",
	"11110101110", "11010000100", "11010010000", "11010011100",
)
_STOP = "1100011101011"
_START_B, _START_C = 104, 105


def _values(text):
	"""Code C for all-digit even-length data (denser), else Code B."""
	if re.fullmatch(r"(\d\d)+", text) and len(text) >= 4:
		return _START_C, [int(text[i : i + 2]) for i in range(0, len(text), 2)]
	vals = []
	for ch in text:
		o = ord(ch)
		if not 32 <= o <= 127:
			ch = "?"
			o = 63
		vals.append(o - 32)
	return _START_B, vals


def modules(text):
	start, vals = _values(text)
	checksum = start + sum(i * v for i, v in enumerate(vals, 1))
	seq = [start, *vals, checksum % 103]
	return "".join(_PATTERNS[v] for v in seq) + _STOP


def svg(text, height_mm=10, max_width_mm=None, module_mm=0.33, quiet=10):
	"""Bars as an inline SVG. Width = modules x module_mm, shrunk to max_width_mm if needed."""
	text = (text or "").strip()
	if not text:
		return ""
	bits = modules(text)
	total = len(bits) + 2 * quiet
	width = total * module_mm
	if max_width_mm and width > max_width_mm:
		width = max_width_mm
	rects, x, i = [], quiet, 0
	while i < len(bits):
		if bits[i] == "1":
			j = i
			while j < len(bits) and bits[j] == "1":
				j += 1
			rects.append(f'<rect x="{x + i}" y="0" width="{j - i}" height="10"/>')
			i = j
		else:
			i += 1
	return (
		f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.2f}mm" height="{height_mm}mm" '
		f'viewBox="0 0 {total} 10" preserveAspectRatio="none" shape-rendering="crispEdges">'
		f'<rect width="{total}" height="10" fill="#fff"/><g fill="#000">{"".join(rects)}</g></svg>'
	)
