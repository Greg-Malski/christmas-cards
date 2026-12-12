import itertools
import re

import pytest

from christmas_cards.labels import Avery5160, label_rect, render_label_pdf


def test_avery_5160_describes_thirty_labels_on_a_letter_sheet():
    stock = Avery5160()

    assert isinstance(__import__("inspect").getattr_static(Avery5160, "Columns"), property)
    assert stock.Columns == 3
    assert stock.Rows == 10
    assert stock.PerSheet == 30
    assert stock.PageWidth == pytest.approx(8.5 * 72)
    assert stock.PageHeight == pytest.approx(11 * 72)


def test_label_slots_match_avery_5160_margins():
    top_left = label_rect(0)
    assert top_left.Page == 0
    assert top_left.X == pytest.approx(0.1875 * 72)
    assert top_left.Y == pytest.approx(11 * 72 - 0.5 * 72 - 72)
    assert top_left.Width == pytest.approx(2.625 * 72)
    assert top_left.Height == pytest.approx(72)

    next_column = label_rect(1)
    gap = next_column.X - (top_left.X + top_left.Width)
    assert gap == pytest.approx(0.125 * 72)

    second_row = label_rect(3)
    assert second_row.X == pytest.approx(top_left.X)
    assert second_row.Y == pytest.approx(top_left.Y - 72)

    assert label_rect(29).Page == 0
    assert label_rect(30).Page == 1
    assert label_rect(30).X == pytest.approx(top_left.X)
    assert label_rect(30).Y == pytest.approx(top_left.Y)


def test_labels_fit_on_the_page_without_overlapping():
    rects = [label_rect(slot) for slot in range(30)]
    page_width = 8.5 * 72
    page_height = 11 * 72

    for rect in rects:
        assert rect.X >= 0
        assert rect.Y >= 0
        assert rect.X + rect.Width <= page_width + 1e-6
        assert rect.Y + rect.Height <= page_height + 1e-6

    for first, second in itertools.combinations(rects, 2):
        separated = (
            first.X + first.Width <= second.X + 1e-6
            or second.X + second.Width <= first.X + 1e-6
            or first.Y + first.Height <= second.Y + 1e-6
            or second.Y + second.Height <= first.Y + 1e-6
        )
        assert separated


def test_pdf_page_count_follows_the_sheet_and_skip():
    block = ["The Chen Family", "48 Birch Ave", "Ann Arbor, MI 48104"]

    assert page_count(render_label_pdf([block] * 30)) == 1
    assert page_count(render_label_pdf([block] * 31)) == 2
    assert page_count(render_label_pdf([block], skip=29)) == 1
    assert b"The Chen Family" in render_label_pdf([block])

    with pytest.raises(ValueError):
        render_label_pdf([])
    with pytest.raises(ValueError):
        render_label_pdf([block], skip=30)


def test_the_name_is_bold_and_larger_than_the_street():
    pdf = render_label_pdf([["The Chen Family", "48 Birch Ave", "Ann Arbor, MI 48104"]])

    assert b"Helvetica-Bold" in pdf
    sizes = [float(size) for size in re.findall(rb"(\d+(?:\.\d+)?) Tf", pdf)]
    assert sizes
    assert max(sizes) == pytest.approx(min(sizes) + 2)


def test_address_lines_sit_below_the_name():
    pdf = render_label_pdf([["Ada & Lee Quinn", "12 Maple St", "Troy, MI 48083"]])
    baselines = [float(y) for y in re.findall(rb"1 0 0 1 [\d.]+ ([\d.]+) Tm", pdf)]

    assert len(baselines) == 3
    gaps = [baselines[index] - baselines[index + 1] for index in range(len(baselines) - 1)]
    assert min(gaps) >= 12


def test_long_lines_still_render():
    pdf = render_label_pdf([["A" * 80, "B" * 80, "Ann Arbor, MI 48104"]])
    assert pdf.startswith(b"%PDF")


def page_count(pdf: bytes) -> int:
    return len(re.findall(rb"/Type\s*/Page(?!s)", pdf))
