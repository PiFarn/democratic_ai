from democratic_ai.code_architect import (
    audit_python_package,
    audit_uploaded_sources,
)


def test_external_python_project_audit(tmp_path):
    project = tmp_path / "external_project"
    project.mkdir()

    (project / "core.py").write_text(
        "def calculate(x):\n    return x * 2\n",
        encoding="utf-8",
    )

    (project / "service.py").write_text(
        "from core import calculate\n"
        "def execute(x):\n"
        "    return calculate(x)\n",
        encoding="utf-8",
    )

    report = audit_python_package(str(project))

    assert report.is_valid
    assert "core" in report.modules
    assert "service" in report.modules
    assert ("service", "core") in report.imports


def test_external_python_nested_cycle(tmp_path):
    project = tmp_path / "external_nested"
    project.mkdir()

    (project / "a.py").write_text(
        "from .subpackage.b import run\n",
        encoding="utf-8",
    )

    subpackage = project / "subpackage"
    subpackage.mkdir()

    (subpackage / "__init__.py").write_text("", encoding="utf-8")

    (subpackage / "b.py").write_text(
        "from ..a import helper\n",
        encoding="utf-8",
    )

    report = audit_python_package(str(project))

    assert not report.is_valid
    assert report.cycles


def test_external_multilanguage_cycle():
    sources = {
        "tensor.hpp": '#include "graph.hpp"\nstruct Tensor {};\n',
        "graph.hpp": '#include "tensor.hpp"\nclass Graph {};\n',
    }

    report = audit_uploaded_sources("external_cpp", sources)

    assert "C/C++" in report.languages
    assert not report.is_valid
    assert report.cycles


def test_external_python_public_api():
    sources = {
        "calculator.py": (
            "def add(a: int, b: int) -> int:\n"
            "    return a + b\n"
        )
    }

    report = audit_uploaded_sources("external_calculator", sources)

    assert report.is_valid
    assert "calculator" in report.public_api
    assert any(
        api.startswith("add(")
        for api in report.public_api["calculator"]
    )


def test_external_forbidden_dependency(tmp_path):
    project = tmp_path / "external_guardrail"
    project.mkdir()

    (project / "core.py").write_text(
        "def calculate():\n    return 42\n",
        encoding="utf-8",
    )

    (project / "web_ui.py").write_text(
        "from core import calculate\n",
        encoding="utf-8",
    )

    report = audit_python_package(
        str(project),
        forbidden_deps=[("web_ui", "core")],
    )

    assert not report.is_valid
    assert report.layer_violations


def test_external_typescript_project():
    sources = {
        "engine.ts": (
            "export function calculate(x: number): number {\n"
            "    return x * 2;\n"
            "}\n"
        )
    }

    report = audit_uploaded_sources("external_ts", sources)

    assert "JS/TS" in report.languages
    assert report.is_valid
    assert report.public_api["engine"]

def test_simulate_nested_patch_preserves_module_identity(tmp_path):
    from democratic_ai.code_architect import simulate_patch_on_package

    project = tmp_path / "external_project"
    services = project / "services"
    services.mkdir(parents=True)

    (project / "runner.py").write_text(
        "VALUE = 'root'\n",
        encoding="utf-8",
    )

    (services / "__init__.py").write_text("", encoding="utf-8")

    (services / "runner.py").write_text(
        "VALUE = 'nested'\n",
        encoding="utf-8",
    )

    report = simulate_patch_on_package(
        str(project),
        "services/runner.py",
        "VALUE = 'patched'\n",
    )

    assert "runner" in report.modules
    assert "services.runner" in report.modules
    assert report.is_valid


def test_simulate_patch_does_not_overwrite_root_module(tmp_path):
    from democratic_ai.code_architect import simulate_patch_on_package

    project = tmp_path / "external_project"
    services = project / "services"
    services.mkdir(parents=True)

    (project / "runner.py").write_text(
        "VALUE = 'root'\n",
        encoding="utf-8",
    )

    (services / "__init__.py").write_text("", encoding="utf-8")

    (services / "runner.py").write_text(
        "VALUE = 'nested'\n",
        encoding="utf-8",
    )

    report = simulate_patch_on_package(
        str(project),
        "services/runner.py",
        "VALUE = 'patched'\n",
    )

    assert len(report.modules) == 2
    assert "runner" in report.modules
    assert "services.runner" in report.modules


def test_simulate_patch_rejects_path_outside_project(tmp_path):
    import pytest
    from democratic_ai.code_architect import simulate_patch_on_package

    project = tmp_path / "external_project"
    project.mkdir()

    with pytest.raises(ValueError):
        simulate_patch_on_package(
            str(project),
            "../outside.py",
            "VALUE = 42\n",
        )

def test_simulate_patch_rejects_symlink_outside_project(tmp_path):
    import pytest
    from democratic_ai.code_architect import simulate_patch_on_package

    project = tmp_path / "project"
    outside = tmp_path / "outside"

    project.mkdir()
    outside.mkdir()

    (outside / "secret.py").write_text(
        "VALUE = 42\n",
        encoding="utf-8",
    )

    (project / "linked.py").symlink_to(outside / "secret.py")

    with pytest.raises(ValueError):
        simulate_patch_on_package(
            str(project),
            "linked.py",
            "VALUE = 100\n",
        )
