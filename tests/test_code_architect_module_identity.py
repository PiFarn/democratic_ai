from democratic_ai.code_architect import audit_python_package


def test_nested_modules_have_qualified_names(tmp_path):
    project = tmp_path / "external_project"

    (project / "database").mkdir(parents=True)
    (project / "services").mkdir(parents=True)

    (project / "core.py").write_text(
        "def root(): pass\n",
        encoding="utf-8",
    )

    (project / "database" / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (project / "database" / "core.py").write_text(
        "def database_core(): pass\n",
        encoding="utf-8",
    )

    (project / "services" / "__init__.py").write_text(
        "",
        encoding="utf-8",
    )

    (project / "services" / "core.py").write_text(
        "def services_core(): pass\n",
        encoding="utf-8",
    )

    report = audit_python_package(str(project))

    assert report.is_valid

    assert set(report.modules) == {
        "core",
        "database.core",
        "services.core",
    }


def test_nested_imports_use_qualified_names(tmp_path):
    project = tmp_path / "external_project"

    (project / "database").mkdir(parents=True)
    (project / "services").mkdir(parents=True)

    (project / "database" / "core.py").write_text(
        "def calculate(): return 42\n",
        encoding="utf-8",
    )

    (project / "services" / "runner.py").write_text(
        "from database.core import calculate\n",
        encoding="utf-8",
    )

    report = audit_python_package(str(project))

    assert ("services.runner", "database.core") in report.imports
