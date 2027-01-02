from democratic_ai.code_architect import audit_python_package


def test_multiple_imports(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    for name in ("module_1", "module__2"):
        (project / f"{name}.py").write_text("VALUE = 1\n")

    (project / "runner.py").write_text(
        "import module_1, module__2\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "module_1") in report.imports
    assert ("runner", "module__2") in report.imports


def test_import_alias(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    (project / "module_1.py").write_text("VALUE = 1\n")
    (project / "runner.py").write_text(
        "import module_1 as MonModule\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "module_1") in report.imports


def test_from_import_multiple_submodules(tmp_path):
    project = tmp_path / "project"
    package = project / "un_module"
    package.mkdir(parents=True)

    (package / "__init__.py").write_text("")
    (package / "un_sous_module.py").write_text("VALUE = 1\n")
    (package / "un_autre_sous_module.py").write_text("VALUE = 2\n")

    (project / "runner.py").write_text(
        "from un_module import (\n"
        "    un_sous_module,\n"
        "    un_autre_sous_module,\n"
        ")\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "un_module.un_sous_module") in report.imports
    assert ("runner", "un_module.un_autre_sous_module") in report.imports


def test_from_import_symbol_not_submodule(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    (project / "module.py").write_text(
        "VALUE = 42\n"
        "def calculate(): return VALUE\n"
    )

    (project / "runner.py").write_text(
        "from module import calculate\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "module") in report.imports


def test_import_inside_function(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    (project / "core.py").write_text("VALUE = 42\n")

    (project / "runner.py").write_text(
        "def execute():\n"
        "    import core\n"
        "    return core.VALUE\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "core") in report.imports


def test_relative_import(tmp_path):
    project = tmp_path / "project"
    (project / "services").mkdir(parents=True)
    (project / "database").mkdir()

    (project / "services" / "runner.py").write_text(
        "from ..database import core\n"
    )

    (project / "database" / "core.py").write_text(
        "VALUE = 42\n"
    )

    report = audit_python_package(str(project))

    assert ("services.runner", "database.core") in report.imports

def test_absolute_import_with_package_prefix(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    (project / "core.py").write_text("VALUE = 42\n")
    (project / "runner.py").write_text(
        "from project import core\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "core") in report.imports


def test_absolute_import_with_nested_package_prefix(tmp_path):
    project = tmp_path / "project"
    (project / "database").mkdir(parents=True)

    (project / "database" / "core.py").write_text(
        "VALUE = 42\n"
    )

    (project / "runner.py").write_text(
        "import project.database.core\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "database.core") in report.imports


def test_external_import_does_not_match_internal_module(tmp_path):
    project = tmp_path / "project"
    project.mkdir()

    (project / "core.py").write_text("VALUE = 42\n")

    (project / "runner.py").write_text(
        "import thirdparty.core\n"
    )

    report = audit_python_package(str(project))

    assert ("runner", "core") not in report.imports
    assert report.is_valid
