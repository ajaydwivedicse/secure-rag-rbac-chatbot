
import os
import requests
import streamlit as st


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Secure Enterprise RAG",
    page_icon="🔐",
    layout="wide",
    initial_sidebar_state="expanded"
)

API_URL = os.getenv(
    "API_BASE_URL",
    st.secrets.get(
        "API_BASE_URL",
        "http://127.0.0.1:8000"
    )
)

# --------------------------------------------------
# ROLE LABELS
# --------------------------------------------------

ROLE_LABELS = {
    "engineering": "Engineering Department",
    "finance": "Finance Department",
    "marketing": "Marketing Department",
    "hr": "HR Department",
    "c_level": "C-Level Executive",
    "employee": "Employee Level"
}


# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        max-width: 1150px;
    }

    [data-testid="stSidebar"] {
        border-right: 1px solid rgba(128,128,128,.2);
    }

    .app-subtitle {
        color: #888;
        margin-top: -12px;
    }

    .user-card {
        padding: 16px;
        border-radius: 12px;
        background: rgba(100,130,180,.10);
        border: 1px solid rgba(128,128,128,.2);
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

def initialize_state():

    defaults = {
        "authenticated": False,
        "chat_history": [],
        "auth": None,
        "username": None,
        "role": None
    }

    for key, value in defaults.items():

        if key not in st.session_state:
            st.session_state[key] = value


initialize_state()


# --------------------------------------------------
# AUTHENTICATION
# --------------------------------------------------

def login(username, password):

    try:

        response = requests.get(
            f"{API_URL}/login",
            auth=(username, password),
            timeout=10
        )

        response.raise_for_status()

        data = response.json()

        st.session_state.auth = (username, password)
        st.session_state.username = username
        st.session_state.role = data["role"]
        st.session_state.authenticated = True
        st.session_state.chat_history = []

        st.rerun()

    except requests.exceptions.HTTPError:

        st.error("Invalid username or password.")

    except requests.exceptions.RequestException:

        st.error(
            "Cannot connect to FastAPI. "
            "Please check the backend server."
        )

    except (KeyError, ValueError):

        st.error(
            "Invalid login response received from the backend."
        )


def logout():

    for key in list(st.session_state.keys()):
        del st.session_state[key]

    st.rerun()


# --------------------------------------------------
# CHAT MANAGEMENT
# --------------------------------------------------

def start_new_chat():

    st.session_state.chat_history = []


# --------------------------------------------------
# SOURCE DISPLAY
# --------------------------------------------------

def display_sources(sources):

    """
    Display unique source filenames without
    interpreting document names as Markdown.
    """

    if isinstance(sources, dict):
        sources = [sources]

    elif isinstance(sources, str):
        sources = [sources]

    valid_sources = []

    for source in sources or []:

        if isinstance(source, dict):

            filename = (
                source.get("filename")
                or source.get("source")
                or source.get("name")
            )

        else:
            filename = source

        if filename and str(filename).strip():

            valid_sources.append(
                str(filename).strip()
            )

    # Remove duplicate source names

    valid_sources = list(
        dict.fromkeys(valid_sources)
    )

    if not valid_sources:

        st.caption("No source references returned.")
        return

    for filename in valid_sources:

        st.text(f"📄 {filename}")


# --------------------------------------------------
# RETRIEVAL EVIDENCE DISPLAY
# --------------------------------------------------

def display_evidence(documents):

    """
    Display retrieved document content as plain text.
    Content stays inside expandable evidence sections.
    """

    if isinstance(documents, dict):
        documents = [documents]

    valid_documents = []

    for doc in documents or []:

        if not isinstance(doc, dict):
            continue

        content = doc.get("content")

        if content and str(content).strip():

            valid_documents.append(doc)

    if not valid_documents:

        st.caption(
            "No authorized document matches were retrieved."
        )

        return

    for doc in valid_documents:

        filename = (
            doc.get("filename")
            or "Unknown document"
        )

        department = (
            doc.get("department")
            or "Unknown department"
        )

        rank = doc.get("rank", "-")
        distance = doc.get("distance", "-")

        content = str(
            doc.get("content", "")
        ).strip()

        with st.expander(
            f"📄 {filename} · {department}"
        ):

            st.caption(
                f"Rank: {rank} | Distance: {distance}"
            )

            st.text(content)


# --------------------------------------------------
# LOGIN SCREEN
# --------------------------------------------------

if not st.session_state.authenticated:

    st.title(
        "🔐 Secure Enterprise Document Assistant"
    )

    st.markdown(
        '<p class="app-subtitle">'
        'AI-powered document question answering '
        'with role-based access control.'
        '</p>',
        unsafe_allow_html=True
    )

    st.divider()

    left, center, right = st.columns([1, 1.3, 1])

    with center:

        st.subheader("Welcome back")

        st.write(
            "Sign in with your enterprise credentials."
        )

        with st.form("login_form"):

            username = st.text_input(
                "Username",
                placeholder="Enter username"
            )

            password = st.text_input(
                "Password",
                type="password",
                placeholder="Enter password"
            )

            submitted = st.form_submit_button(
                "Sign in",
                use_container_width=True,
                type="primary"
            )

            if submitted:

                if username.strip() and password:

                    login(
                        username.strip(),
                        password
                    )

                else:

                    st.warning(
                        "Please enter username and password."
                    )

        st.caption(
            "Your document access is controlled "
            "by your assigned access role."
        )


# --------------------------------------------------
# AUTHENTICATED CHAT APPLICATION
# --------------------------------------------------

else:

    # --------------------------------------------------
    # SIDEBAR
    # --------------------------------------------------

    with st.sidebar:

        st.title("🔐 Secure RAG")

        st.caption(
            "Enterprise Document Assistant"
        )

        st.divider()

        st.markdown("**SIGNED IN AS**")

        role_label = ROLE_LABELS.get(
            st.session_state.role,
            "Unknown Role"
        )

        st.markdown(
            f"""
            <div class="user-card">
                <strong>{st.session_state.username}</strong><br>
                <span style="color:gray">
                    {role_label}
                </span>
            </div>
            """,
            unsafe_allow_html=True
        )

        st.divider()

        st.button(
            "＋ New Chat",
            use_container_width=True,
            on_click=start_new_chat
        )

        st.button(
            "Logout",
            use_container_width=True,
            on_click=logout
        )

        st.divider()

        st.caption(
            "Access control is enforced by the FastAPI backend."
        )


    # --------------------------------------------------
    # MAIN CHAT AREA
    # --------------------------------------------------

    st.title(
        "Enterprise Document Assistant"
    )

    st.caption(
        f"Welcome, {st.session_state.username}. "
        "Ask questions about documents you are "
        "authorized to access."
    )

    st.divider()


    # --------------------------------------------------
    # EMPTY CHAT SCREEN
    # --------------------------------------------------

    if not st.session_state.chat_history:

        st.subheader(
            "How can I help you today?"
        )

        st.write(
            "Ask a question about your accessible "
            "enterprise documents."
        )

        st.markdown("**Example questions**")

        st.markdown("""
        - What are the company's core values?
        - Summarize the latest department report.
        - What are the key responsibilities of my department?
        """)


    # --------------------------------------------------
    # RENDER PREVIOUS CHAT MESSAGES
    # --------------------------------------------------

    for item in st.session_state.chat_history:

        with st.chat_message(item["role"]):

            st.markdown(item["content"])

            if item["role"] == "assistant":

                with st.expander("Sources"):

                    display_sources(
                        item.get("sources", [])
                    )

                with st.expander("Retrieval evidence"):

                    display_evidence(
                        item.get("documents", [])
                    )


    # --------------------------------------------------
    # NEW USER QUESTION
    # --------------------------------------------------

    prompt = st.chat_input(
        "Ask your question..."
    )

    if prompt:

        # Display and store user message

        st.session_state.chat_history.append({
            "role": "user",
            "content": prompt
        })

        with st.chat_message("user"):

            st.markdown(prompt)


        # Get assistant response

        with st.chat_message("assistant"):

            with st.spinner(
                "Searching authorized documents..."
            ):

                try:

                    response = requests.post(
                        f"{API_URL}/chat",
                        json={"message": prompt},
                        auth=st.session_state.auth,
                        timeout=120
                    )

                    response.raise_for_status()

                    result = response.json()

                    # Extract response data

                    answer = (
                        result.get("answer")
                        or "No answer returned."
                    )

                    sources = (
                        result.get("sources") or []
                    )

                    documents = (
                        result.get("retrieved_documents") or []
                    )


                    # Display answer

                    st.markdown(answer)


                    # Display sources

                    with st.expander("Sources"):

                        display_sources(sources)


                    # Display retrieval evidence

                    with st.expander("Retrieval evidence"):

                        display_evidence(documents)


                    # Save assistant response

                    st.session_state.chat_history.append({

                        "role": "assistant",

                        "content": answer,

                        "sources": sources,

                        "documents": documents

                    })


                except requests.exceptions.HTTPError:

                    try:

                        detail = response.json().get(
                            "detail",
                            "Request failed."
                        )

                    except ValueError:

                        detail = (
                            "The backend returned "
                            "an invalid response."
                        )

                    st.error(
                        f"Backend error "
                        f"({response.status_code}): {detail}"
                    )


                except requests.exceptions.Timeout:

                    st.error(
                        "The request timed out. "
                        "Please try again."
                    )


                except requests.exceptions.RequestException:

                    st.error(
                        "Could not reach FastAPI. "
                        "Check whether the backend is running."
                    )
