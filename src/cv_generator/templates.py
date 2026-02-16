from sqlmodel import Session, select
from .models import Template

BASIC_TEMPLATE = r"""
\documentclass[10pt,a4paper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[default]{lato}
\usepackage{geometry}
\geometry{left=1cm,right=1cm,top=1cm,bottom=1cm}
\usepackage{hyperref}

\begin{document}
\pagestyle{empty}

\begin{center}
    {\Huge \textbf{ {{ basics.name }} }} \\ \vspace{0.2cm}
    {{ basics.email }} | {{ basics.phone }} \\
    {{ basics.summary }}
\end{center}

\section*{Experience}
\hrule
\vspace{0.2cm}
{% for job in work %}
\noindent \textbf{ {{ job.company }} } \hfill {{ job.startDate }} - {{ job.endDate }} \\
\textit{ {{ job.position }} } \\
{{ job.summary }}
\vspace{0.2cm}
{% endfor %}

\section*{Education}
\hrule
\vspace{0.2cm}
{% for edu in education %}
\noindent \textbf{ {{ edu.institution }} } \hfill {{ edu.startDate }} - {{ edu.endDate }} \\
{{ edu.area }}
\vspace{0.2cm}
{% endfor %}

\end{document}
"""

def seed_templates(session: Session):
    existing = session.exec(select(Template).where(Template.name == "Basic")).first()
    if not existing:
        t = Template(name="Basic", description="Simple clean layout", latex_source=BASIC_TEMPLATE)
        session.add(t)
        session.commit()
