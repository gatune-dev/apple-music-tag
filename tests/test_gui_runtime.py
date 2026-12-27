import sys

from apit.gui_runtime import configure_tcl_tk_environment


def test_discovers_matching_tcl_and_tk_directories(tmp_path):
    tcl = tmp_path / "tcl" / "tcl8.6"
    tk = tmp_path / "tcl" / "tk8.6"
    tcl.mkdir(parents=True)
    tk.mkdir(parents=True)
    (tcl / "init.tcl").write_text("# Tcl")
    (tk / "tk.tcl").write_text("# Tk")
    environment = {}

    configure_tcl_tk_environment(base_prefix=tmp_path, environ=environment)

    assert environment == {
        "TCL_LIBRARY": str(tcl),
        "TK_LIBRARY": str(tk),
    }


def test_discovers_tcl_tk_inside_frozen_application(monkeypatch, tmp_path):
    extraction_root = tmp_path / "_MEI12345"
    tcl = extraction_root / "tcl" / "tcl8.6"
    tk = extraction_root / "tcl" / "tk8.6"
    tcl.mkdir(parents=True)
    tk.mkdir(parents=True)
    (tcl / "init.tcl").write_text("# Tcl")
    (tk / "tk.tcl").write_text("# Tk")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(
        __import__("sys"), "_MEIPASS", str(extraction_root), raising=False
    )
    environment = {}

    configure_tcl_tk_environment(environ=environment)

    assert environment == {
        "TCL_LIBRARY": str(tcl),
        "TK_LIBRARY": str(tk),
    }

def test_discovers_pyinstaller_separate_tcl_tk_data_roots(monkeypatch, tmp_path):
    extraction_root = tmp_path / "_MEI12345"
    tcl = extraction_root / "_tcl_data" / "tcl8.6"
    tk = extraction_root / "_tk_data" / "tk8.6"
    tcl.mkdir(parents=True)
    tk.mkdir(parents=True)
    (tcl / "init.tcl").write_text("# Tcl")
    (tk / "tk.tcl").write_text("# Tk")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", str(extraction_root), raising=False)
    environment = {}

    configure_tcl_tk_environment(environ=environment)

    assert environment == {
        "TCL_LIBRARY": str(tcl),
        "TK_LIBRARY": str(tk),
    }

def test_keeps_valid_explicit_tcl_tk_paths(tmp_path):
    tcl = tmp_path / "custom-tcl"
    tk = tmp_path / "custom-tk"
    tcl.mkdir()
    tk.mkdir()
    (tcl / "init.tcl").write_text("# Tcl")
    (tk / "tk.tcl").write_text("# Tk")
    environment = {"TCL_LIBRARY": str(tcl), "TK_LIBRARY": str(tk)}

    configure_tcl_tk_environment(base_prefix=tmp_path / "unused", environ=environment)

    assert environment["TCL_LIBRARY"] == str(tcl)
    assert environment["TK_LIBRARY"] == str(tk)


def test_reports_actionable_error_when_tcl_tk_are_missing(tmp_path):
    try:
        configure_tcl_tk_environment(base_prefix=tmp_path, environ={})
    except RuntimeError as error:
        assert "Tcl/Tk" in str(error)
        assert "Repair or reinstall Python" in str(error)
    else:
        raise AssertionError("Expected missing Tcl/Tk to be reported")
