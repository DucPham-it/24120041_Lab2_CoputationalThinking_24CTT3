from pathlib import Path
import tomllib

import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError


def get_secret_section(section_name: str) -> dict:
    try:
        return dict(st.secrets[section_name])
    except (StreamlitSecretNotFoundError, KeyError, FileNotFoundError):
        pass

    secrets_path = Path(__file__).resolve().parents[3] / ".streamlit" / "secrets.toml"
    if not secrets_path.exists():
        return {}

    try:
        with secrets_path.open("rb") as secrets_file:
            secrets_data = tomllib.load(secrets_file)
    except tomllib.TOMLDecodeError:
        return {}

    section = secrets_data.get(section_name, {})
    return dict(section) if isinstance(section, dict) else {}
