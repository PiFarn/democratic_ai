from democratic_ai.code_architect import (
    ArchitectureReport,
    build_patch_repair_prompt,
)


def make_invalid_report(
    modules=None,
    imports=None,
    cycles=None,
    public_api=None,
    layer_violations=None,
):
    return ArchitectureReport(
        is_valid=False,
        package_name="project",
        modules=modules or [],
        imports=imports or [],
        cycles=cycles or [],
        layer_violations=layer_violations or [],
        public_api=public_api or {},
        languages=["Python"],
    )


def test_repair_prompt_extracts_public_api_from_proposed_code():
    report = make_invalid_report(
        modules=["core", "runner"],
        imports=[("runner", "core")],
        layer_violations=[
            "Violation architecturale : "
            "'runner' dépend de 'core' (interdit)."
        ],
    )

    proposed_code = (
        "def calculate(value: int) -> int:\n"
        "    return value * 2\n"
        "\n"
        "class Calculator:\n"
        "    pass\n"
    )

    prompt = build_patch_repair_prompt(
        report,
        "runner.py",
        proposed_code,
    )

    assert "calculate(value: int) -> int" in prompt
    assert "class Calculator" in prompt
    assert "Symboles publics détectés" in prompt


def test_repair_prompt_extracts_dependencies_from_proposed_code():
    report = make_invalid_report(
        modules=["core", "runner"],
        imports=[("runner", "core")],
        cycles=[
            ["core", "runner", "core"],
        ],
    )

    proposed_code = (
        "import core\n"
        "\n"
        "def execute():\n"
        "    return core.calculate()\n"
    )

    prompt = build_patch_repair_prompt(
        report,
        "runner.py",
        proposed_code,
    )

    assert "Dépendances détectées" in prompt
    assert "core" in prompt


def test_repair_prompt_identifies_problematic_cycle_dependency():
    report = make_invalid_report(
        modules=["core", "runner"],
        imports=[("runner", "core")],
        cycles=[
            ["core", "runner", "core"],
        ],
        public_api={
            "runner": ["execute()"],
        },
    )

    proposed_code = (
        "from core import calculate\n"
        "\n"
        "def execute():\n"
        "    return calculate()\n"
    )

    prompt = build_patch_repair_prompt(
        report,
        "runner.py",
        proposed_code,
    )

    assert "core -> runner -> core" in prompt
    assert "DÉPLACER LE CODE" in prompt
    assert "INVERSION DE DÉPENDANCE" in prompt
    assert "core" in prompt
