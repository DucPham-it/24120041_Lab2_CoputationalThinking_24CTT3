import html
from collections import deque
from datetime import datetime
from pathlib import Path
import tomllib

import requests
import streamlit as st
from streamlit.errors import StreamlitSecretNotFoundError

from api_client import (
    get_conversation_messages,
    get_conversations,
    get_current_user,
    google_login,
    login,
    send_chat,
    signup,
)

st.set_page_config(
    page_title="Mika Frontend",
    layout="wide",
    initial_sidebar_state="collapsed",
)

ACTIVE_MESSAGE_LIMIT = 50
TASK_NEW_CHAT = "__new__"
SESSION_TOKEN_PARAM = "session_token"
GOOGLE_TOKEN_PARAM = "id_token"
WELCOME = {
    "role": "assistant",
    "content": "Xin chào, tôi là Mika. Tôi có thể giúp gì cho bạn?",
}


def init_state():
    st.session_state.setdefault("user", None)
    st.session_state.setdefault("messages", deque([WELCOME], maxlen=ACTIVE_MESSAGE_LIMIT))
    st.session_state.setdefault("show_signup", False)
    st.session_state.setdefault("show_login", True)
    st.session_state.setdefault("conversations", [])
    st.session_state.setdefault("pending_taskbar_selection", None)
    st.session_state.setdefault("taskbar_selection", TASK_NEW_CHAT)
    st.session_state.setdefault("active_conversation_id", TASK_NEW_CHAT)
    st.session_state.setdefault("loaded_conversation_id", TASK_NEW_CHAT)
    st.session_state.setdefault("current_conversation_title", "Chat mới")
    st.session_state.setdefault("current_conversation_updated_at", None)


def inject_styles():
    css_path = Path(__file__).with_name("styles.css")
    if not css_path.exists():
        return

    st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def set_active_messages(messages: list[dict] | None = None):
    payload = messages or [WELCOME]
    st.session_state.messages = deque(payload, maxlen=ACTIVE_MESSAGE_LIMIT)


def set_new_chat_view():
    set_active_messages([WELCOME])
    st.session_state.active_conversation_id = TASK_NEW_CHAT
    st.session_state.loaded_conversation_id = TASK_NEW_CHAT
    st.session_state.current_conversation_title = "Chat mới"
    st.session_state.current_conversation_updated_at = None


def queue_taskbar_selection(selection: str):
    st.session_state.pending_taskbar_selection = selection


def apply_pending_taskbar_selection():
    pending_selection = st.session_state.pending_taskbar_selection
    if not pending_selection:
        return

    st.session_state.taskbar_selection = pending_selection
    st.session_state.pending_taskbar_selection = None


def load_google_login_url():
    try:
        google_cfg = st.secrets["google-login"]
        return dict(google_cfg).get("google-url")
    except (StreamlitSecretNotFoundError, KeyError, FileNotFoundError):
        pass

    secrets_path = Path(__file__).resolve().parents[1] / ".streamlit" / "secrets.toml"
    if not secrets_path.exists():
        return None

    try:
        with secrets_path.open("rb") as secrets_file:
            data = tomllib.load(secrets_file)
    except tomllib.TOMLDecodeError:
        return None

    google_cfg = data.get("google-login", {})
    return google_cfg.get("google-url")


def load_conversations_list():
    if not st.session_state.user:
        st.session_state.conversations = []
        return

    try:
        fetched_items = get_conversations(st.session_state.user["idToken"], limit=20)
        existing_map = {
            conversation.get("id"): conversation
            for conversation in st.session_state.conversations
            if conversation.get("id")
        }
        merged_items = []

        fetched_ids = set()

        for conversation in fetched_items:
            conversation_id = conversation.get("id")
            fetched_ids.add(conversation_id)
            if conversation_id in existing_map:
                merged_items.append({**existing_map[conversation_id], **conversation})
            else:
                merged_items.append(conversation)

        for conversation_id, conversation in existing_map.items():
            if conversation_id not in fetched_ids:
                merged_items.append(conversation)

        merged_items.sort(
            key=lambda item: (
                item.get("updated_at").timestamp()
                if hasattr(item.get("updated_at"), "timestamp")
                else str(item.get("updated_at") or "")
            ),
            reverse=True,
        )
        st.session_state.conversations = merged_items
    except Exception:
        pass


def remember_current_conversation(conversation_id: str, title: str | None = None, updated_at=None):
    if conversation_id == TASK_NEW_CHAT:
        st.session_state.current_conversation_title = "Chat mới"
        st.session_state.current_conversation_updated_at = None
        return

    st.session_state.current_conversation_title = title or st.session_state.current_conversation_title
    st.session_state.current_conversation_updated_at = updated_at or datetime.now()


def upsert_local_conversation(conversation_id: str, title: str, updated_at):
    updated_items = []
    found = False

    for conversation in st.session_state.conversations:
        if conversation.get("id") == conversation_id:
            updated_items.append(
                {
                    **conversation,
                    "title": title,
                    "updated_at": updated_at,
                }
            )
            found = True
        else:
            updated_items.append(conversation)

    if not found:
        updated_items.append(
            {
                "id": conversation_id,
                "title": title,
                "updated_at": updated_at,
                "model": "qwen2.5:3b",
            }
        )

    updated_items.sort(
        key=lambda item: (
            item.get("updated_at").timestamp()
            if hasattr(item.get("updated_at"), "timestamp")
            else str(item.get("updated_at") or "")
        ),
        reverse=True,
    )
    st.session_state.conversations = updated_items


def load_selected_conversation_messages(conversation_id: str):
    if not st.session_state.user or conversation_id == TASK_NEW_CHAT:
        set_new_chat_view()
        return

    messages = get_conversation_messages(
        st.session_state.user["idToken"],
        conversation_id,
        limit=ACTIVE_MESSAGE_LIMIT,
    )
    set_active_messages(messages)
    st.session_state.active_conversation_id = conversation_id
    st.session_state.loaded_conversation_id = conversation_id
    selected = next(
        (conversation for conversation in st.session_state.conversations if conversation.get("id") == conversation_id),
        None,
    )
    remember_current_conversation(
        conversation_id,
        title=selected.get("title") if selected else st.session_state.current_conversation_title,
        updated_at=selected.get("updated_at") if selected else st.session_state.current_conversation_updated_at,
    )


def load_workspace_data():
    load_conversations_list()
    set_new_chat_view()


def clear_google_query_params():
    try:
        if GOOGLE_TOKEN_PARAM in st.query_params:
            del st.query_params[GOOGLE_TOKEN_PARAM]
    except Exception:
        pass


def clear_session_query_param():
    try:
        if SESSION_TOKEN_PARAM in st.query_params:
            del st.query_params[SESSION_TOKEN_PARAM]
    except Exception:
        pass


def persist_session_query_param(id_token: str):
    try:
        st.query_params[SESSION_TOKEN_PARAM] = id_token
    except Exception:
        pass


def render_error_banner(message: str):
    safe_message = html.escape(str(message))
    st.markdown(
        f"""
        <div class="error-banner">{safe_message}</div>
        """,
        unsafe_allow_html=True,
    )


def get_query_param_value(params, key: str):
    raw_value = params.get(key)
    if isinstance(raw_value, list):
        return raw_value[0] if raw_value else None
    return raw_value


def build_session_user(id_token: str):
    profile = get_current_user(id_token)
    return {
        "email": profile["email"],
        "uid": profile["uid"],
        "idToken": id_token,
    }


def restore_session_from_query():
    if st.session_state.user:
        return

    session_token = get_query_param_value(st.query_params, SESSION_TOKEN_PARAM)
    if not session_token:
        return

    try:
        st.session_state.user = build_session_user(session_token)
        st.session_state.taskbar_selection = TASK_NEW_CHAT
        load_workspace_data()
    except requests.HTTPError:
        clear_session_query_param()
    except Exception:
        clear_session_query_param()


def handle_google_login_callback():
    if st.session_state.user:
        return

    params = st.query_params
    id_token = get_query_param_value(params, GOOGLE_TOKEN_PARAM)

    if not id_token:
        return

    try:
        user = google_login(id_token)
        st.session_state.user = user
        st.session_state.taskbar_selection = TASK_NEW_CHAT
        load_workspace_data()
        persist_session_query_param(user["idToken"])
        clear_google_query_params()
        st.success("Đăng nhập Google thành công")
        st.rerun()
    except requests.HTTPError as exc:
        render_error_banner(f"Đăng nhập Google thất bại: {exc}")
        clear_google_query_params()
    except Exception as exc:
        render_error_banner(f"Lỗi xử lý Google login: {exc}")
        clear_google_query_params()


def switch_to_signup():
    st.session_state.show_signup = True
    st.session_state.show_login = False
    st.rerun()


def switch_to_login():
    st.session_state.show_signup = False
    st.session_state.show_login = True
    st.rerun()


def reset_current_chat():
    st.session_state.taskbar_selection = TASK_NEW_CHAT
    set_new_chat_view()


def logout():
    st.session_state.user = None
    st.session_state.conversations = []
    queue_taskbar_selection(TASK_NEW_CHAT)
    set_new_chat_view()
    clear_session_query_param()
    clear_google_query_params()
    st.rerun()


def summarize_text(text: str, limit: int = 32) -> str:
    clean_text = " ".join(str(text).split())
    if len(clean_text) <= limit:
        return clean_text
    return f"{clean_text[:limit].rstrip()}..."


def format_log_time(raw_value) -> str:
    if not raw_value:
        return "Cuộc trò chuyện trước đó"

    if isinstance(raw_value, str):
        try:
            parsed = datetime.fromisoformat(raw_value.replace("Z", "+00:00"))
            return parsed.strftime("%d/%m %H:%M")
        except ValueError:
            return raw_value

    if hasattr(raw_value, "strftime"):
        return raw_value.strftime("%d/%m %H:%M")

    return "Cuộc trò chuyện trước đó"


def get_conversation_by_id(conversation_id: str | None):
    if not conversation_id or conversation_id == TASK_NEW_CHAT:
        return None

    for conversation in st.session_state.conversations:
        if conversation.get("id") == conversation_id:
            return conversation
    return None


def get_selected_conversation():
    return get_conversation_by_id(st.session_state.taskbar_selection)


def get_loaded_conversation():
    return get_conversation_by_id(st.session_state.loaded_conversation_id)


def get_active_conversation():
    return get_conversation_by_id(get_active_conversation_id())


def get_active_conversation_id():
    active_id = st.session_state.active_conversation_id
    if active_id != TASK_NEW_CHAT:
        return active_id
    if st.session_state.loaded_conversation_id != TASK_NEW_CHAT:
        return st.session_state.loaded_conversation_id
    if st.session_state.taskbar_selection != TASK_NEW_CHAT:
        return st.session_state.taskbar_selection
    return None


def build_taskbar_items():
    items = [
        {
            "key": TASK_NEW_CHAT,
            "label": "Task 1 · Chat mới",
            "caption": "Tạo một cuộc hội thoại mới từ đầu.",
        }
    ]

    for index, conversation in enumerate(st.session_state.conversations, start=2):
        items.append(
            {
                "key": conversation.get("id", f"conversation-{index}"),
                "label": f"Task {index} · {summarize_text(conversation.get('title', 'Cuộc trò chuyện cũ'))}",
                "caption": format_log_time(conversation.get("updated_at")),
            }
        )

    active_key = get_active_conversation_id() or TASK_NEW_CHAT
    if active_key != TASK_NEW_CHAT and active_key not in {item["key"] for item in items}:
        items.append(
            {
                "key": active_key,
                "label": f"Task {len(items) + 1} · {summarize_text(st.session_state.current_conversation_title, 32)}",
                "caption": format_log_time(st.session_state.current_conversation_updated_at),
            }
        )

    return items


def ensure_valid_task_selection():
    valid_keys = {item["key"] for item in build_taskbar_items()}
    if st.session_state.taskbar_selection not in valid_keys:
        fallback_key = get_active_conversation_id()
        st.session_state.taskbar_selection = fallback_key if fallback_key in valid_keys else TASK_NEW_CHAT


def sync_selected_view():
    selection = st.session_state.taskbar_selection
    if selection == st.session_state.loaded_conversation_id:
        st.session_state.active_conversation_id = selection
        return

    if selection == TASK_NEW_CHAT:
        set_new_chat_view()
        return

    try:
        load_selected_conversation_messages(selection)
    except requests.HTTPError as exc:
        st.error(f"Không thể tải cuộc hội thoại: {exc}")
        reset_current_chat()
    except Exception as exc:
        st.error(f"Lỗi tải cuộc hội thoại: {exc}")
        reset_current_chat()


def render_google_login_link():
    google_login_url = load_google_login_url()

    if google_login_url:
        st.markdown(
            f"""
            <a class="auth-link" href="{google_login_url}" target="_self">
                Tiếp tục với Google
            </a>
            """,
            unsafe_allow_html=True,
        )
    else:
        st.info(
            "Chưa cấu hình Google-login trong secrets. "
            "Hãy thêm URL đăng nhập Google để dùng tính năng này."
        )


def login_form():
    st.markdown(
        """
        <section class="panel-heading">
            <p class="eyebrow">Đăng nhập</p>
            <h2>Welcome to Mika Chat</h2>

        </section>
        """,
        unsafe_allow_html=True,
    )

    with st.form("login_form", clear_on_submit=False):
        email = st.text_input("Email", placeholder="name@example.com")
        password = st.text_input("Mật khẩu", type="password", placeholder="Nhập mật khẩu")
        primary_col, secondary_col = st.columns(2, gap="small")
        with primary_col:
            submitted = st.form_submit_button("Đăng nhập", use_container_width=True)
        with secondary_col:
            goto_signup = st.form_submit_button("Tạo tài khoản", use_container_width=True)

    if goto_signup:
        switch_to_signup()

    if submitted:
        try:
            user = login(email, password)
            st.session_state.user = user
            st.session_state.taskbar_selection = TASK_NEW_CHAT
            load_workspace_data()
            persist_session_query_param(user["idToken"])
            st.success("Đăng nhập thành công")
            st.rerun()
        except requests.HTTPError as exc:
            render_error_banner(f"Đăng nhập thất bại: {exc}")
        except Exception as exc:
            render_error_banner(f"Lỗi đăng nhập: {exc}")

    st.markdown("<p class='divider-label'>hoặc</p>", unsafe_allow_html=True)
    render_google_login_link()


def signup_form():
    st.markdown(
        """
        <section class="panel-heading">
            <p class="eyebrow">Đăng ký</p>
            <h2>Tạo tài khoản mới</h2>
        </section>
        """,
        unsafe_allow_html=True,
    )

    with st.form("signup_form", clear_on_submit=False):
        email = st.text_input("Email", placeholder="name@example.com")
        password = st.text_input("Mật khẩu", type="password", placeholder="Tạo mật khẩu")
        primary_col, secondary_col = st.columns(2, gap="small")
        with primary_col:
            submitted = st.form_submit_button("Tạo tài khoản", use_container_width=True)
        with secondary_col:
            goto_login = st.form_submit_button("Quay lại đăng nhập", use_container_width=True)

    if goto_login:
        switch_to_login()

    if submitted:
        try:
            signup(email, password)
            st.success("Tạo tài khoản thành công, hãy đăng nhập")
            switch_to_login()
        except requests.HTTPError as exc:
            render_error_banner(f"Đăng ký thất bại: {exc}")
        except Exception as exc:
            render_error_banner(f"Lỗi đăng ký: {exc}")


def render_auth_page():
    st.markdown("<div class='auth-page-marker'></div>", unsafe_allow_html=True)

    left_spacer, auth_col, right_spacer = st.columns([0.35, 1, 0.35], gap="large")

    with left_spacer:
        st.empty()

    with auth_col:
        if st.session_state.show_signup:
            signup_form()
        else:
            login_form()

    with right_spacer:
        st.empty()


def render_taskbar():
    task_items = build_taskbar_items()
    option_keys = [item["key"] for item in task_items]
    label_map = {item["key"]: item["label"] for item in task_items}
    captions = [item["caption"] for item in task_items]

    st.markdown(
        """
        <section class="taskbar-shell">
            <p class="eyebrow">Logs</p>
            <h2>Cuộc trò chuyện</h2>
        </section>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Chat mới", key="sidebar_new_chat", use_container_width=True):
        reset_current_chat()
        st.rerun()

    with st.container(height=540, border=False):
        st.radio(
            "Taskbar",
            options=option_keys,
            captions=captions,
            format_func=lambda key: label_map[key],
            key="taskbar_selection",
            label_visibility="collapsed",
        )

def render_message_feed():
    with st.container(height=620, border=False):
        for msg in list(st.session_state.messages):
            role = msg.get("role", "assistant")
            with st.chat_message(role):
                st.markdown(str(msg.get("content", "")))


def append_local_message(role: str, content: str):
    st.session_state.messages.append({"role": role, "content": content})


def handle_chat_submission(prompt: str):
    clean_prompt = prompt.strip()
    if not clean_prompt:
        st.warning("Hãy nhập nội dung trước khi gửi.")
        return

    selected_conversation = get_active_conversation() or get_loaded_conversation() or get_selected_conversation()
    conversation_id = get_active_conversation_id()

    append_local_message("user", clean_prompt)

    try:
        with st.spinner("Mika đang phản hồi..."):
            response = send_chat(
                st.session_state.user["idToken"],
                clean_prompt,
                conversation_id=conversation_id,
            )
    except Exception as exc:
        append_local_message("assistant", f"Lỗi backend: {exc}")
        st.rerun()
        return

    now = datetime.now()
    new_conversation_id = response.get("conversation_id") or conversation_id
    reply = response.get("reply", "Mika chưa trả về nội dung.")
    conversation_title = (
        response.get("title")
        or (selected_conversation.get("title") if selected_conversation else None)
        or summarize_text(clean_prompt, limit=48)
    )
    append_local_message("assistant", reply)
    remember_current_conversation(
        new_conversation_id or TASK_NEW_CHAT,
        title=conversation_title,
        updated_at=now,
    )

    if new_conversation_id:
        upsert_local_conversation(new_conversation_id, conversation_title, now)

    load_conversations_list()

    if new_conversation_id:
        st.session_state.active_conversation_id = new_conversation_id
        queue_taskbar_selection(new_conversation_id)
        st.session_state.loaded_conversation_id = new_conversation_id
    else:
        set_new_chat_view()

    st.rerun()


def render_chat_composer():
    prompt = st.chat_input("Nhập câu hỏi...", key="chatbox_input")
    if prompt:
        handle_chat_submission(prompt)


def render_account_sidebar():
    email = html.escape(st.session_state.user["email"])
    conversation_count = len(st.session_state.conversations)

    st.markdown(
        f"""
        <section class="summary-card account-shell">
            <p class="eyebrow">Tài khoản</p>
            <h3>{email}</h3>
            <p>Đang có {conversation_count} conversation trong lịch sử.</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    if st.button("Làm mới logs", key="refresh_conversations", use_container_width=True):
        load_conversations_list()
        st.rerun()

    if st.button("Đăng xuất", key="logout_button", use_container_width=True):
        logout()


def render_chatbox_panel():
    active_conversation = get_active_conversation()

    if not active_conversation and st.session_state.active_conversation_id == TASK_NEW_CHAT:
        heading = "Chat mới"
        subheading = "Nhập tin nhắn để bắt đầu một conversation mới."
    else:
        heading = (
            html.escape(active_conversation.get("title", "Cuộc trò chuyện"))
            if active_conversation
            else html.escape(st.session_state.current_conversation_title or "Cuộc trò chuyện")
        )
        subheading = (
            f"Cập nhật gần nhất lúc {html.escape(format_log_time(active_conversation.get('updated_at')))}."
            if active_conversation
            else f"Cập nhật gần nhất lúc {html.escape(format_log_time(st.session_state.current_conversation_updated_at))}."
        )

    st.markdown(
        f"""
        <section class="tab-heading chatbox-shell">
            <p class="eyebrow">Chatbox</p>
            <h2>{heading}</h2>
            <p>{subheading}</p>
        </section>
        """,
        unsafe_allow_html=True,
    )

    render_message_feed()
    render_chat_composer()


def render_workspace():
    apply_pending_taskbar_selection()
    ensure_valid_task_selection()
    sync_selected_view()

    sidebar_col, content_col = st.columns([0.72, 2.48], gap="large")

    with sidebar_col:
        render_taskbar()
        render_account_sidebar()

    with content_col:
        render_chatbox_panel()


init_state()
inject_styles()
restore_session_from_query()
handle_google_login_callback()

if st.session_state.user:
    render_workspace()
else:
    render_auth_page()
