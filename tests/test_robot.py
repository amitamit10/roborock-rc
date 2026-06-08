from robot import clamp, build_move_params


def test_clamp_upper():
    assert clamp(2.0, -1.0, 1.0) == 1.0


def test_clamp_lower():
    assert clamp(-2.0, -1.0, 1.0) == -1.0


def test_clamp_within():
    assert clamp(0.5, -1.0, 1.0) == 0.5


def test_build_move_params():
    p = build_move_params(0.5, -0.3)
    assert p == [{"omega": -0.3, "velocity": 0.5, "duration": 0.15}]


def test_build_move_params_clamps_velocity():
    p = build_move_params(2.0, 0.0)
    assert p[0]["velocity"] == 1.0


def test_build_move_params_clamps_omega():
    p = build_move_params(0.0, -5.0)
    assert p[0]["omega"] == -1.0


def test_build_move_params_stop():
    p = build_move_params(0.0, 0.0)
    assert p[0]["velocity"] == 0.0
    assert p[0]["omega"] == 0.0
