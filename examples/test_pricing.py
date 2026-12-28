from pricing import discount


def test_round_dollars():
    assert discount(100) == 5
    assert discount(200) == 10
    assert discount(300) == 15
