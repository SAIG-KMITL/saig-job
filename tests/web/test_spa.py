from fastapi.testclient import TestClient

from saig_job.core.config import load_config
from saig_job.web.app import create_app


def make_client(tmp_path, static_dir):
    config_file = tmp_path / "config.yaml"
    config_file.write_text(f"state_dir: {tmp_path}\njobs_root: {tmp_path / 'jobs'}\n")
    return TestClient(create_app(load_config(config_file), drop_privileges=False, static_dir=static_dir))


def test_spa_serves_index_for_page_paths_and_files(tmp_path):
    static = tmp_path / "static"
    (static / "assets").mkdir(parents=True)
    (static / "index.html").write_text("<div id=app></div>")
    (static / "assets" / "app.js").write_text("console.log(1)")
    client = make_client(tmp_path, static)
    assert client.get("/jobs/3").text == "<div id=app></div>"
    assert client.get("/assets/app.js").text == "console.log(1)"
    assert client.get("/../../etc/passwd").text == "<div id=app></div>"


def test_unknown_api_path_is_json_404_not_the_page(tmp_path):
    static = tmp_path / "static"
    static.mkdir()
    (static / "index.html").write_text("page")
    response = make_client(tmp_path, static).get("/api/nope")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"
