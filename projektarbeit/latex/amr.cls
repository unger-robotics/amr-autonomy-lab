% AMR-Projektarbeit mit KOMA-Script. Gestaltung nach dem hellen Notizenstil
% von Jan Unger in schreiben_md_pdf, Stand 491767d. Siehe README.md.
\NeedsTeXFormat{LaTeX2e}
\ProvidesClass{amr}[2026/12/30 v2.2 AMR-Projektarbeit]
\DeclareOption*{\PassOptionsToClass{\CurrentOption}{scrreprt}}
\ProcessOptions\relax
\LoadClass[fontsize=11pt,a4paper,parskip=half-,headings=normal,
  numbers=noenddot,listof=totoc,bibliography=totoc,captions=tableheading]{scrreprt}

\RequirePackage[ngerman]{babel}
\RequirePackage[table]{xcolor}
\definecolor{amrdark}{HTML}{0B131E}
\definecolor{amrnavy}{HTML}{1D2C40}
\definecolor{amrline}{HTML}{C9D5E2}
\definecolor{amrcyan}{HTML}{007A99}
\definecolor{amrred}{HTML}{C1121F}
\definecolor{amrtxt}{HTML}{1A2430}
\definecolor{amrmut}{HTML}{5C6E82}
\definecolor{amrzebra}{HTML}{EDF4F6}

\RequirePackage{amsmath}
\RequirePackage{fontspec}
\RequirePackage{unicode-math}
\setmainfont{texgyrepagella-regular.otf}[BoldFont=texgyrepagella-bold.otf,
  ItalicFont=texgyrepagella-italic.otf,BoldItalicFont=texgyrepagella-bolditalic.otf]
\setmathfont{texgyrepagella-math.otf}
% Die Schriften kommen über die Suchpfade des Makefiles aus schreiben_md_pdf.
\IfFileExists{Oswald-Regular.ttf}{%
  \newfontfamily\amrheading{Oswald-Regular.ttf}[BoldFont=Oswald-SemiBold.ttf]
  \setmonofont{JetBrainsMono-Regular.ttf}[BoldFont=JetBrainsMono-Bold.ttf,
    ItalicFont=JetBrainsMono-Italic.ttf,RawFeature=-calt,Scale=0.85]
}{%
  \typeout{AMR: Ohne Notizenvorlage mit den Schriften aus TeX Live.}
  \setsansfont{texgyreheros-regular.otf}[BoldFont=texgyreheros-bold.otf,Scale=0.93]
  \newcommand{\amrheading}{\sffamily}
  \setmonofont{lmmono10-regular.otf}[Scale=0.97]
}
\RequirePackage{microtype}
\RequirePackage{graphicx}
\RequirePackage{setspace}
\setstretch{1.08}
\RequirePackage{etoolbox}
\RequirePackage{needspace}
\RequirePackage[left=26mm,right=26mm,top=27mm,bottom=25mm,
  headheight=17pt,headsep=13pt,footskip=28pt]{geometry}

% Die Kapitel übernehmen die oberste Gliederungsebene der Notizenvorlage.
\setkomafont{disposition}{\amrheading\bfseries\color{amrtxt}}
\setkomafont{chapter}{\LARGE\color{amrcyan}}
\setkomafont{section}{\Large}
\setkomafont{subsection}{\large\mdseries\color{amrmut}}
\setkomafont{paragraph}{\normalsize\color{amrnavy}}
\RedeclareSectionCommand[beforeskip=0pt,afterskip=12pt]{chapter}
\RedeclareSectionCommand[beforeskip=-14pt,afterskip=5pt]{section}
\RedeclareSectionCommand[beforeskip=-10pt,afterskip=4pt]{subsection}
\renewcommand{\chapterlinesformat}[3]{%
  \@hangfrom{#2}{#3}\par\nobreak\vspace{2pt}%
  {\color{amrline}\hrule height 1pt}}
\renewcommand{\labelitemi}{\textcolor{amrcyan}{\small\textbullet}}
\DeclareTOCStyleEntry[numwidth=2.2em]{tocline}{chapter}
\DeclareTOCStyleEntries[numwidth=3.5em]{tocline}{section,subsection}

\RequirePackage[headsepline=0.6pt]{scrlayer-scrpage}
\clearpairofpagestyles
\automark{chapter}
\setkomafont{pageheadfoot}{\amrheading\small\color{amrmut}}
\setkomafont{pagenumber}{\amrheading\small\color{amrmut}}
\setkomafont{headsepline}{\color{amrline}}
\ihead{Autonomes Fahren im Raum}
\ohead{\headmark}
\cfoot*{\pagemark}
\pagestyle{scrheadings}

\RequirePackage{tabularx}
\newcolumntype{L}{>{\raggedright\arraybackslash\hspace{0pt}}X}
\newcommand{\amrhead}[1]{\textcolor{white}{\bfseries #1}}
\AtBeginEnvironment{table}{\rowcolors{2}{amrzebra}{white}%
  \renewcommand{\arraystretch}{1.32}\setlength{\tabcolsep}{5pt}}
\setkomafont{caption}{\small\color{amrmut}}
\setkomafont{captionlabel}{\bfseries}
\KOMAoptions{captions=nooneline}
\setcapindent{0pt}
\RequirePackage{hyperref}
\RequirePackage{qrcode}
\hypersetup{colorlinks=true,linkcolor=amrcyan,urlcolor=amrcyan,citecolor=amrcyan,
  pdfstartview=Fit,pdftitle={Autonomous Mobile Robot – Autonomes Fahren im Raum},
  pdfsubject={AMR-Fahrzeuglabor},pdfauthor={Jan Unger},pdflang={de-DE}}
\AtBeginDocument{\color{amrtxt}}

% Das Titelblatt verwendet die originalen Webmedien aus dem AMR-Projekt.
% Beide Links bleiben auch bei einem Bau ohne Notizenvorlage erhalten.
\newcommand{\amrmodell}[1]{\href{https://www.messlabor.cloud/\#amr}{#1}}
\newcommand{\amrfoto}[1]{\href{https://www.messlabor.cloud/assets/amr.png}{#1}}

% Die beiden Motive nutzen je eine halbe Zeile mit 5 mm Zwischenraum.
% Der Ausschnitt der 1280 × 960 px großen PNG folgt dem Seitenverhältnis
% der Zeichnung (700 : 566). Nur Hintergrund am linken und rechten Rand entfällt.
\newcommand{\amrvergleich}{%
  \begingroup
  \sffamily\setlength{\parskip}{0pt}%
  \noindent\begin{minipage}[t]{\dimexpr(\linewidth-5mm)/2\relax}
    \amrmodell{\includegraphics[width=\linewidth]{out/amr.pdf}}\par
    \vspace{4mm}
    \amrmodell{\texttt{01}\quad\textcolor{amrdark}{\large\bfseries Interaktives Modell}}\par
    \vspace{1.5mm}
    {\small\color{amrmut}\ttfamily AMR \textcolor{amrcyan}{/} FAHRZEUGLABOR\par}
  \end{minipage}\hfill
  \begin{minipage}[t]{\dimexpr(\linewidth-5mm)/2\relax}
    \amrfoto{\includegraphics[trim=46.36bp 0 46.36bp 0,clip,width=\linewidth]{../../hardware/media/amr-seitenansicht_web.png}}\par
    \vspace{4mm}
    \amrfoto{\texttt{02}\quad\textcolor{amrdark}{\large\bfseries Aufbau in der Werkstatt}}\par
    \vspace{1.5mm}
    {\small\color{amrmut}\ttfamily WERKSTATTFOTO\enspace\textperiodcentered\enspace 30.12.2026\par}
  \end{minipage}\par
  \endgroup
}
\newcommand{\maketitlepage}{%
  \newgeometry{left=20mm,right=20mm,top=20mm,bottom=22mm}
  \begin{titlepage}
    \raggedright\amrheading
    \noindent\IfFileExists{logo-jan-rund-klein.pdf}{%
      \raisebox{-3mm}{\includegraphics[width=11mm]{logo-jan-rund-klein.pdf}}\hspace{3mm}}{}%
    {\bfseries\color{amrdark}ROBOTIK \& FAHRZEUGTECHNIK}\hfill
    {\small\color{amrmut}PROJEKTARBEIT\enspace/\enspace VDI 2206}\par
    \vspace{2mm}
    {\color{amrcyan}\hrule height 1.4pt}
    \vspace{7mm}
    \resizebox{.95\linewidth}{!}{\bfseries\fontsize{40}{46}\selectfont
      \color{amrdark}Autonomous Mobile Robot}\par
    {\fontsize{22}{27}\selectfont\color{amrcyan}Autonomes Fahren im Raum\par}
    \vspace{10mm}
    \amrvergleich
    \vfill
    \noindent{\large\bfseries\color{amrdark}Jan Unger}\hfill
    {\color{amrmut}Projektstand\enspace 28. Dezember 2026}\par
    \medskip
    {\color{amrline}\hrule height 0.7pt}
    \vspace{3mm}
    \noindent\begin{minipage}[c]{\dimexpr\linewidth-32mm\relax}
      \amrmodell{\large\bfseries AMR im Messlabor drehen}\par
      \amrmodell{www.messlabor.cloud/\#amr}\par
      \href{https://github.com/unger-robotics/amr-autonomy-lab}{%
        \small\color{amrmut}github.com/unger-robotics/amr-autonomy-lab}%
    \end{minipage}\hfill
    \begin{minipage}[c]{22mm}
      \raggedleft\amrmodell{\XeTeXLinkBox{\color{black}%
        \qrcode*[height=21mm,level=M]{https://www.messlabor.cloud/\#amr}}}%
    \end{minipage}\par
  \end{titlepage}%
  \restoregeometry
}
\newcommand{\abstractpage}[1]{\addchap{Zusammenfassung}#1\clearpage}
\endinput
