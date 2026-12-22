
st.markdown("""
<style>
/* ===================================
   ZARF POS - PURE BLACK & WHITE
   =================================== */

/* Main application */
.stApp {
    background: #000000 !important;
    color: #FFFFFF !important;
}

/* Main content */
.main,
.main .block-container {
    background: #000000 !important;
    color: #FFFFFF !important;
}

/* All text */
html, body, p, span, label, div,
h1, h2, h3, h4, h5, h6 {
    color: #FFFFFF !important;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: #000000 !important;
    border-right: 2px solid #FFFFFF !important;
}

section[data-testid="stSidebar"] * {
    color: #FFFFFF !important;
}

/* Headers */
h1, h2, h3, h4 {
    color: #FFFFFF !important;
    font-weight: 800 !important;
}

/* Buttons */
.stButton > button {
    background: #FFFFFF !important;
    color: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
    font-weight: 800 !important;
    box-shadow: none !important;
    opacity: 1 !important;
}

.stButton > button:hover {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
}

/* Input fields */
.stTextInput input,
.stNumberInput input,
.stTextArea textarea,
.stDateInput input,
.stTimeInput input {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
    -webkit-text-fill-color: #FFFFFF !important;
    opacity: 1 !important;
}

/* Select boxes */
.stSelectbox div[data-baseweb="select"],
.stMultiSelect div[data-baseweb="select"] {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
}

/* Dropdown menu */
div[data-baseweb="popover"],
div[data-baseweb="menu"],
ul[role="listbox"] {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
}

li[role="option"] {
    background: #000000 !important;
    color: #FFFFFF !important;
}

li[role="option"]:hover {
    background: #FFFFFF !important;
    color: #000000 !important;
}

/* Metric cards */
div[data-testid="stMetric"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
    padding: 18px !important;
    box-shadow: none !important;
}

div[data-testid="stMetric"] label,
div[data-testid="stMetric"] div {
    color: #FFFFFF !important;
}

/* Dataframes and tables */
div[data-testid="stDataFrame"],
div[data-testid="stTable"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
}

div[data-testid="stDataFrame"] * {
    color: #FFFFFF !important;
}

/* Tabs */
button[data-baseweb="tab"] {
    background: #000000 !important;
    color: #FFFFFF !important;
    border-bottom: 2px solid #FFFFFF !important;
    opacity: 1 !important;
}

button[data-baseweb="tab"][aria-selected="true"] {
    background: #FFFFFF !important;
    color: #000000 !important;
}

/* Expanders */
div[data-testid="stExpander"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
}

/* Alerts and messages */
div[data-testid="stAlert"] {
    background: #000000 !important;
    color: #FFFFFF !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
}

/* Checkboxes and radio buttons */
.stCheckbox label,
.stRadio label {
    color: #FFFFFF !important;
}

/* Horizontal lines */
hr {
    border: none !important;
    border-top: 2px solid #FFFFFF !important;
}

/* Links */
a {
    color: #FFFFFF !important;
    text-decoration: underline !important;
}

/* Remove shadows and gradients everywhere */
* {
    box-shadow: none !important;
    text-shadow: none !important;
    background-image: none !important;
}

/* Scrollbar */
::-webkit-scrollbar {
    width: 10px;
    background: #000000;
}

::-webkit-scrollbar-thumb {
    background: #FFFFFF;
    border: 2px solid #000000;
}

/* Text selection */
::selection {
    background: #FFFFFF;
    color: #000000;
}

/* File uploader */
section[data-testid="stFileUploader"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
}

/* Form containers */
div[data-testid="stForm"] {
    background: #000000 !important;
    border: 2px solid #FFFFFF !important;
    border-radius: 0px !important;
}

</style>
""", unsafe_allow_html=True)
