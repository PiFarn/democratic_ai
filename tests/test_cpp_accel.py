from democratic_ai.cpp_accel import fast_saturate_paths, is_cpp_accel_available

def test_cpp_accelerator_path_congruence():
    # 0: id, 1: g, 2: g^2, 3: g^3, 4: g^4
    # Équation : g^3 (3) == id (0) => g^4 (4) doit être identifié à g (1)
    lengths = [0, 1, 2, 3, 4]
    eqs = [(3, 0)]
    concats = [
        (1, 1, 2),  # g * g = g^2
        (2, 1, 3),  # g^2 * g = g^3
        (3, 1, 4),  # g^3 * g = g^4
        (0, 1, 1),  # id * g = g
    ]
    roots = fast_saturate_paths(lengths, eqs, concats)
    assert roots[3] == roots[0]
    assert roots[4] == roots[1]
    assert is_cpp_accel_available() in (True, False)
