from app.cv.geometry import cross, iou, point_in_polygon

SQUARE = [(0.2, 0.2), (0.8, 0.2), (0.8, 0.8), (0.2, 0.8)]


def test_left_of_arrow_is_negative() -> None:
    """Contract 4.3: side A (left of p1->p2 on screen) is negative."""
    # arrow pointing right on screen: its left is "up" (smaller y)
    assert cross((0.5, 0.4), (0.0, 0.5), (1.0, 0.5)) < 0
    assert cross((0.5, 0.6), (0.0, 0.5), (1.0, 0.5)) > 0


def test_point_in_polygon() -> None:
    assert point_in_polygon((0.5, 0.5), SQUARE)
    assert not point_in_polygon((0.9, 0.5), SQUARE)


def test_iou() -> None:
    assert iou((0, 0, 1, 1), (0, 0, 1, 1)) == 1
    assert iou((0, 0, 1, 1), (2, 2, 3, 3)) == 0
    assert 0.3 < iou((0, 0, 2, 2), (1, 0, 3, 2)) < 0.34
