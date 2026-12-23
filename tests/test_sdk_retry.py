import pytest
import requests

from utils import sdwan_config, sdwan_sdk
from utils.sdwan_sdk import SdkCallError, sdk_call_json


class FakeClient:
    """Rest stand-in: raises `failures` read timeouts before succeeding."""

    def __init__(self, failures):
        self.failures = failures
        self.calls = 0

    def _call(self, *args, **kwargs):
        self.calls += 1
        if self.calls <= self.failures:
            raise requests.exceptions.ReadTimeout("Read timed out. (read timeout=90)")
        return {"ok": True}

    get = put = post = delete = _call


@pytest.fixture
def client(monkeypatch):
    def make(failures):
        fake = FakeClient(failures)
        monkeypatch.setattr(sdwan_sdk, "_get_or_create_client", lambda _cfg: fake)
        return fake

    monkeypatch.setattr(
        sdwan_config,
        "manager_api",
        sdwan_config.ManagerApi(read_timeout=90, max_attempts=3, wait=0),
    )
    return make


def test_put_retried_after_timeout(client):
    fake = client(failures=2)
    assert sdk_call_json(None, "PUT", "/dataservice/settings/x", data={}) == {
        "ok": True
    }
    assert fake.calls == 3


def test_put_gives_up_after_max_attempts(client):
    fake = client(failures=5)
    with pytest.raises(SdkCallError, match="Read timed out"):
        sdk_call_json(None, "PUT", "/dataservice/settings/x", data={})
    assert fake.calls == 3


def test_post_not_retried(client):
    fake = client(failures=1)
    with pytest.raises(SdkCallError):
        sdk_call_json(None, "POST", "/dataservice/certificate/generate/csr", data={})
    assert fake.calls == 1


def test_rest_client_gets_configured_timeout(monkeypatch):
    seen = {}

    def fake_rest(**kwargs):
        seen.update(kwargs)
        return object()

    monkeypatch.setattr(sdwan_sdk, "Rest", fake_rest)
    monkeypatch.setattr(
        sdwan_config,
        "manager_api",
        sdwan_config.ManagerApi(read_timeout=77, max_attempts=3, wait=0),
    )

    class Cfg:
        mgmt_ip, port, username, password = "192.0.2.1", "443", "admin", "x"

    sdwan_sdk._create_client_with_retry(Cfg)
    assert seen["timeout"] == 77
