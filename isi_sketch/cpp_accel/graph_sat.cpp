#include <cstdint>
#include <vector>

extern "C" {

// Saturation rapide par Union-Find de chemins représentés par des tableaux d'indices entiers
// Applique les unions d'équations de chemins (eq_lhs[k] == eq_rhs[k]) puis ferme par congruence
void saturate_path_congruence(
    int32_t num_paths,
    const int32_t* path_lengths,
    const int32_t* eq_lhs,
    const int32_t* eq_rhs,
    int32_t num_eqs,
    const int32_t* concat_left,
    const int32_t* concat_right,
    const int32_t* concat_res,
    int32_t num_concats,
    int32_t* out_parent
) {
    std::vector<int32_t> parent(num_paths);
    for (int32_t i = 0; i < num_paths; ++i) parent[i] = i;

    auto find_root = [&](int32_t x) {
        while (parent[x] != x) {
            parent[x] = parent[parent[x]];
            x = parent[x];
        }
        return x;
    };

    auto unite = [&](int32_t a, int32_t b) {
        int32_t ra = find_root(a);
        int32_t rb = find_root(b);
        if (ra == rb) return false;
        if (path_lengths[rb] < path_lengths[ra] || (path_lengths[rb] == path_lengths[ra] && rb < ra)) {
            parent[ra] = rb;
        } else {
            parent[rb] = ra;
        }
        return true;
    };

    for (int32_t k = 0; k < num_eqs; ++k) {
        unite(eq_lhs[k], eq_rhs[k]);
    }

    // Propagation par congruence jusqu'au point fixe
    bool changed = true;
    while (changed) {
        changed = false;
        for (int32_t c = 0; c < num_concats; ++c) {
            int32_t rl = find_root(concat_left[c]);
            int32_t rr = find_root(concat_right[c]);
            // Recherche d'un représentant canonique pour (rl, rr)
            for (int32_t c2 = 0; c2 < c; ++c2) {
                if (find_root(concat_left[c2]) == rl && find_root(concat_right[c2]) == rr) {
                    if (unite(concat_res[c], concat_res[c2])) {
                        changed = true;
                    }
                    break;
                }
            }
        }
    }

    for (int32_t i = 0; i < num_paths; ++i) {
        out_parent[i] = find_root(i);
    }
}

} // extern "C"
