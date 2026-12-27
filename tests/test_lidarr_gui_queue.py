from pathlib import Path


GUI_SOURCE = (
    Path(__file__).resolve().parents[1] / "src" / "apit" / "gui.py"
)


def test_lidarr_imports_open_the_visible_processing_view():
    source = GUI_SOURCE.read_text(encoding="utf-8")

    assert 'events.put(("lidarr_import_started", imported_album))' in source
    assert 'elif event[0] == "lidarr_import_started":' in source
    assert "show_view(frame)" in source
    assert "root.lift()" in source
    assert "root.focus_force()" in source
    assert 'folder_value.set(str(folder))' in source


def test_lidarr_processing_logs_and_progress_reach_the_processing_window():
    source = GUI_SOURCE.read_text(encoding="utf-8")

    assert 'elif event[0] == "lidarr_import_log":' in source
    assert 'elif event[0] == "lidarr_import_progress":' in source
    assert "append_log(event[1])" in source
    assert "progress_bar.start(12)" in source
    assert 'elif event[0] == "lidarr_import_finished":' in source
    assert "Automatic Lidarr processing completed successfully." in source
    assert "Automatic Lidarr processing failed" in source


def test_manual_and_lidarr_album_jobs_share_one_serial_worker():
    source = GUI_SOURCE.read_text(encoding="utf-8")

    assert 'if running or lidarr_import_worker["active"]:' in source
    assert (
        'if running or lidarr_import_worker["active"] '
        'or lidarr_pending_queue.empty():'
    ) in source
    assert "for imported_album in order_imports_fifo(imports):" in source
