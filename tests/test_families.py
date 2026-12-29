import pytest
from democratic_ai import Arrow, GraphBuilder, Object, SetModel, Sketch, identity
from democratic_ai.families import ExtendedSketch, InductiveFamily, ProjectiveFamily

def test_mono_epi_families_and_purification():
    User, Email, Role = Object("User"), Object("Email"), Object("Role")
    user_email = Arrow(User, "email", Email)
    role_user = Arrow(Role, "assigned_to", User)

    objs, arrs, pairs, comp = GraphBuilder(
        {User, Email, Role}, {user_email, role_user}, max_depth=1
    ).build()
    sk = Sketch(objs, arrs, pairs, composition=comp)

    # Contrainte 1 : email est injective (clé unique sur User)
    # Contrainte 2 : tout User a au moins un Role (couverture épimorphe)
    ext_sk = ExtendedSketch(
        base=sk,
        mono_families=(ProjectiveFamily(User, (user_email,)),),
        epi_families=(InductiveFamily(User, (role_user,)),),
    )

    # Modèle valide
    valid_m = SetModel(
        sk,
        sets={User: ("u1", "u2"), Email: ("a@x.fr", "b@x.fr"), Role: ("r_admin", "r_dev")},
        funcs={
            identity(User): {"u1": "u1", "u2": "u2"},
            identity(Email): {"a@x.fr": "a@x.fr", "b@x.fr": "b@x.fr"},
            identity(Role): {"r_admin": "r_admin", "r_dev": "r_dev"},
            user_email: {"u1": "a@x.fr", "u2": "b@x.fr"},
            role_user: {"r_admin": "u1", "r_dev": "u2"},
        },
    )
    assert ext_sk.validate_model(valid_m) is True

    # Purification : le cône produit fibré généré valide aussi valid_m
    pure_sk = ext_sk.purify()
    assert len(pure_sk.cones) == 1
    SetModel(pure_sk, valid_m.sets, valid_m.funcs)

    # Violation d'unicité (doublon d'email) -> rejetée
    dup_m = SetModel(
        sk,
        sets={User: ("u1", "u2"), Email: ("a@x.fr",), Role: ("r_admin", "r_dev")},
        funcs={
            identity(User): {"u1": "u1", "u2": "u2"},
            identity(Email): {"a@x.fr": "a@x.fr"},
            identity(Role): {"r_admin": "r_admin", "r_dev": "r_dev"},
            user_email: {"u1": "a@x.fr", "u2": "a@x.fr"},
            role_user: {"r_admin": "u1", "r_dev": "u2"},
        },
    )
    with pytest.raises(ValueError, match="Famille monomorphe violée"):
        ext_sk.validate_model(dup_m)
