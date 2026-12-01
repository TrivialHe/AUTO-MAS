import base64
import sys
from typing import Annotated

import pytest
from pydantic import BaseModel
from pydantic_core import PydanticSerializationError

from app.config.fields.encrypted import encrypted
from app.config.fields.hints import UI_MASKED_VALUE
from app.models.legacy_config.base import ConfigItem, EncryptValidator
from app.utils.common.secret_format import MACOS_SECRET_PREFIX
from app.utils.macos import secret

pytestmark = pytest.mark.skipif(sys.platform != "darwin", reason="macOS Keychain")


class Credential(BaseModel):
    token: Annotated[str, encrypted()]


def test_persistence_export_restore_and_foreign_credential(tmp_path, monkeypatch):
    model = Credential(token="测试密钥🔑")
    snapshot = model.model_dump(context={"audience": "persist"})
    assert snapshot["token"].startswith(MACOS_SECRET_PREFIX)
    assert "测试密钥" not in snapshot["token"]
    assert Credential(token="测试密钥🔑").model_dump() != snapshot
    monkeypatch.chdir(tmp_path)
    assert Credential(**snapshot).model_dump(context={"audience": "export"}) == {
        "token": "测试密钥🔑"
    }
    exported = model.model_dump(context={"audience": "export"})
    assert Credential(**exported).model_dump() != snapshot

    windows = base64.b64encode(
        bytes.fromhex("01000000d08c9ddf0115d1118c7a00c04fc297eb")
    ).decode()
    assert Credential(token=windows).model_dump()["token"] == "DPAPI:" + windows
    legacy = ConfigItem("account", "token", "", EncryptValidator())
    legacy.setValue(windows)
    assert legacy.getValue(if_decrypt=False) == windows

    legacy.setValue("old secret")
    saved = legacy.getValue(if_decrypt=False)
    legacy.setValue(saved)
    assert legacy.getValue() == "old secret"

    def denied(*args, **kwargs):
        raise secret.KeychainError("denied")

    monkeypatch.setattr(secret, "_profile_key", denied)
    with pytest.raises(secret.KeychainError):
        legacy.setValue("new secret")
    assert legacy.getValue(if_decrypt=False) == saved
    locked = Credential(**snapshot)
    assert locked.model_dump(context={"audience": "persist"}) == snapshot
    assert locked.model_dump(context={"audience": "api"})["token"] == UI_MASKED_VALUE
    with pytest.raises(PydanticSerializationError, match="无法解密"):
        locked.model_dump(context={"audience": "export"})


def test_authenticated_ciphertext_rejects_wrong_entropy_and_tampering():
    value = secret.dpapi_encrypt("secret", entropy=b"scope")
    assert secret.dpapi_decrypt(value, entropy=b"scope") == "secret"
    with pytest.raises(ValueError):
        secret.dpapi_decrypt(value, entropy=b"other")
    prefix, body = value.rsplit(":", 1)
    data = bytearray(base64.b64decode(body))
    data[-1] ^= 1
    with pytest.raises(ValueError):
        secret.dpapi_decrypt(
            prefix + ":" + base64.b64encode(data).decode(), entropy=b"scope"
        )
