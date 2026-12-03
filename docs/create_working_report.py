"""Build the working academic report template with assignment numbering."""
from pathlib import Path
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "EduResearch_AI_Analysis_Report_WORKING_DRAFT.docx"
CONCEPT = ROOT / 'diagrams' / 'Team7_Architecture_Concept_DRAFT.png'

D = Document()
s = D.sections[0]
s.page_height = Inches(11)
s.page_width = Inches(8.5)
s.top_margin = Inches(.76)
s.bottom_margin = Inches(.7)
s.left_margin = Inches(.82)
s.right_margin = Inches(.82)
s.header_distance = Inches(.3)
s.footer_distance = Inches(.36)
styles = D.styles
normal=styles['Normal']
normal.font.name='Aptos';normal.font.size=Pt(10)
normal.font.color.rgb=RGBColor(36,52,68)
normal.paragraph_format.space_after=Pt(6)
for k,size in [('Title',21),('Heading 1',14),('Heading 2',11.5)]:
 st=styles[k];st.font.name='Aptos';st.font.size=Pt(size);st.font.bold=True;st.font.color.rgb=RGBColor(28,62,94)
 st.paragraph_format.space_before=Pt(8);st.paragraph_format.space_after=Pt(5)

def border(cell, color='C7D8E5'):
  tcPr=cell._tc.get_or_add_tcPr()
  b=OxmlElement('w:tcBorders')
  for side in ['top','left','bottom','right']:
    el=OxmlElement(f'w:{side}');el.set(qn('w:val'),'single');el.set(qn('w:sz'),'7');el.set(qn('w:color'),color);b.append(el)
  tcPr.append(b)

def shade(cell, color='F0F5FA'):
 tcPr=cell._tc.get_or_add_tcPr();sh=OxmlElement('w:shd');sh.set(qn('w:fill'),color);tcPr.append(sh)

def table(headers, rows, col_widths=None):
 tb=D.add_table(rows=1,cols=len(headers));tb.style='Table Grid';tb.autofit=False
 for j,h in enumerate(headers):
  c=tb.rows[0].cells[j];c.text=h;shade(c,'DDECF8')
  for run in c.paragraphs[0].runs:run.font.bold=True
 for i,row in enumerate(rows):
  new=tb.add_row()
  for j,val in enumerate(row):
   c=new.cells[j];c.text=str(val)
   if i%2==0:shade(c,'F5F9FC')
 if col_widths:
  for j,w in enumerate(col_widths):
   tb.columns[j].width=Inches(w)
 D.add_paragraph('')
 return tb

def evidence(number, section, capture):
 t=D.add_table(rows=1,cols=1).cell(0,0)
 shade(t,'FFF7E6');border(t,'DDBF84')
 p=t.paragraphs[0];p.paragraph_format.space_after=Pt(2)
 run=p.add_run(f'Figure {number} — screenshot evidence to insert ({section})');run.bold=True
 p2=t.add_paragraph(capture);p2.paragraph_format.space_after=Pt(1)
 D.add_paragraph('')

def heading(text):D.add_heading(text,1)
def sub(text):D.add_heading(text,2)

# Cover
p=D.add_paragraph('CENTENNIAL COLLEGE  |  COMP 248 — AI SYSTEMS DESIGN');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
D.add_paragraph('\n')
t=D.add_paragraph('EduResearch AI',style='Title');t.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=D.add_paragraph('Multi-Agent Educational Research and Summarization Assistant');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p.runs[0].bold=True
D.add_paragraph('\n')
p=D.add_paragraph('Team 7 — Education (School Level)');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=D.add_paragraph('Project Analysis Report — Working Draft');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
p=D.add_paragraph('Source focus: Ontario Grade 6 Mathematics (Strand B1: Number Sense)');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
D.add_paragraph('\n')
D.add_paragraph('Project purpose: To design a planner–worker multi-agent research system and prototype a curriculum research agent with a ChromaDB retrieval tool and reflective evaluation.')
D.add_page_break()

heading('Table of Contents')
for num,contents in [
 ('1','Rationale and scope'),('2','Research results and official information source'),
 ('3','Design 1.a — Multi-agent architecture, RAG and reflection'),
 ('4','Design 1.b — Main knowledge base and data model'),
 ('5','Design 1.c — UML component and sequence diagrams'),
 ('6','Design 1.d — Responsible AI considerations'),
 ('7','Prototype 2.a–2.d — Implementation and results'),
 ('8','Conclusion and limitations'),('9','Assumptions and references'),
 ('A','Appendix 1: Team meeting register')]:
 p=D.add_paragraph(f'{num}. {contents}');p.paragraph_format.left_indent=Inches(.18)
D.add_paragraph('')
heading('1. Rationale and scope')
D.add_paragraph('School curriculum documents contain detailed learning expectations that take time to search and summarize. EduResearch AI is designed to support a Research Analyst by retrieving official Grade 6 Mathematics content, synthesizing a concise evidence-based response, and checking the response for relevance, completeness, and supporting source citations.')
D.add_paragraph('The full architecture consists of one Planner / Router and three workers: Research, Summarization, and Reflection. The project prototype is deliberately narrower: it demonstrates the Research Worker with a RAG tool and the Reflection Worker. The Planner and dedicated Summarization Worker remain part of the complete design.')
heading('2. Research results and information source')
D.add_paragraph('The Ontario Ministry of Education Grade 6 Mathematics curriculum is the proposed authoritative source. The initial RAG collection focuses on Strand B1 (Number Sense) for a manageable, testable scope. The full Grade 6 curriculum includes additional strands that can be indexed in a later extension.')
D.add_paragraph('Official curriculum overview: https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strands')
D.add_paragraph('Initial RAG page: https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strand-b/b1')
D.add_page_break()

heading('3. Design 1.a — Multi-agent architecture')
sub('1.a.1 — Agent hierarchy, LLM choices, tools, and responsibilities')
roles=[
 ('1. Planner / Router','Planner level','Groq LLM proposed','Classifies questions and routes tasks; no specific retrieval tool','Designed'),
 ('2. Research Worker','Worker level','Groq LLM','Custom ChromaDB retrieval tool to find official evidence','Prototype source'),
 ('3. Summarization Worker','Worker level','Groq LLM proposed','Organizes evidence into cited summaries','Designed'),
 ('4. Reflection Worker','Worker level','Groq LLM','Reviewer evaluates source support, relevance and completeness','Prototype source'),
]
table(['Agent','Hierarchy','LLM','Tool / responsibility','Scope'],roles)
D.add_paragraph('The proposed hierarchy uses one planner above three specialist workers. Reusing a common hosted model simplifies configuration; the disadvantages include network dependence, service limits and the risk of correlated model errors. Retrieval is restricted to the approved curriculum source to help control unsupported claims.')
sub('1.a.1.d — Preliminary agent workflow')
if CONCEPT.exists():
 p=D.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
 p.add_run().add_picture(str(CONCEPT),width=Inches(6.4))
 p=D.add_paragraph('Figure 1. Preliminary planner–worker workflow; detailed workflows for all four agents will accompany the finalized design.');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
D.add_paragraph('The complete process is Research Analyst → Planner → Research → Summarization → Reflection → cited answer. The current prototype combines evidence retrieval and drafting in the Research Worker, with a controlled revision path from Reflection to Research.')
sub('1.a.2 — Naïve RAG capability')
D.add_paragraph('The ingestion process retrieves the official curriculum page, extracts readable text, splits it into 1,000-character chunks with 150-character overlap, generates MiniLM embeddings, and stores the records in ChromaDB. The Research Worker uses a custom tool to retrieve the three closest matching chunks.')
D.add_paragraph('Suggested evaluation measures are Precision@3, Recall@3, mean reciprocal rank, citation validity, answer groundedness and latency. No RAG performance values are claimed until labeled tests are executed.')
sub('1.a.3 — Reflection and evaluation')
D.add_paragraph('The Reflector assigns scores from 0 to 2 for source support, relevance and completeness. A total of at least 5/6, valid retrieved-source citations (or a supported abstention), and confirmed tool usage are required to pass. LangGraph permits at most one revision after a failed review. These LLM-generated scores require further calibration against human review.')
D.add_paragraph('')

heading('4. Design 1.b — Shared knowledge base')
D.add_paragraph('One persistent ChromaDB collection stores document chunk text, embedding vectors, SHA-256 IDs, and metadata (`source_url`, `grade`, `subject`, `chunk_index`). The Research Worker reads from this collection. Other agents consume the retrieved source evidence supplied through workflow state rather than querying the vector store independently.')
table(['Data item','Data type / role'],[
 ('id','SHA-256 string from source URL, chunk index and text'),
 ('document','Cleaned curriculum text chunk'),
 ('embedding','MiniLM semantic vector'),
 ('metadata','Source URL, grade, subject and chunk index'),
 ('workflow state','Question, cited answer, evidence, feedback, attempts and review')])
heading('5. Design 1.c — UML components and interactions')
D.add_paragraph('The component view will identify the Streamlit frontend, agent orchestration, Research and Reflection workers, retrieval tool, persistent ChromaDB, source ingestion module and external Groq service. The sequence diagram will show research requests, vector lookup, answer generation, reflection and the conditional retry. Detailed workflow diagrams are required for each agent.')
evidence('2–4','Design 1.c','Insert the finalized UML component diagram, UML sequence diagram and four individual agent workflows once their interfaces and interactions have been reviewed. Do not substitute an architecture flowchart for a sequence diagram.')
heading('6. Design 1.d — Responsible AI')
D.add_paragraph('Privacy is supported by relying on public curriculum materials instead of private student records. Fairness requires explaining that an Ontario curriculum source does not represent every jurisdiction. Explainability is improved through source URLs and chunk-level citations. Safety and reliability require explicit unsupported-answer handling, a bounded revision loop and visible warnings for review failures.')
heading('7. Prototype 2.a–2.d — Implementation')
sub('2.a — Agent framework and workflow')
D.add_paragraph('The prototype source includes CrewAI Research and Reflection agents, LangChain text splitting, and a LangGraph workflow with shared state and a conditional reflection edge. The initial path is Research → Reflection → end, with at most one additional research attempt when review fails.')
sub('2.b — ChromaDB and RAG tool')
D.add_paragraph('The custom retrieval tool queries a persistent local ChromaDB collection, returns identified source excerpts and records whether it was invoked. The collection is populated from a selected official curriculum page.')
evidence('5','Prototype 2.b','Capture the actual indexing terminal output containing the source URL, chunk count, and stored ChromaDB document count in one legible image. The values must come from your local run.')
D.add_page_break()

sub('2.c — Streamlit frontend')
D.add_paragraph('The frontend accepts a research question, displays the generated answer and source references, and presents the review score and tool-use status. A warning is shown if the result does not satisfy the reflection criteria.')
evidence('6','Prototype 2.c','Capture the Streamlit page with the submitted question, complete response, expandable evidence list and review score. Avoid browser windows showing credentials.')
sub('2.d — Tool-using agent and reflective agent')
D.add_paragraph('The Research Worker must call the curriculum search tool before drafting an answer. The Reflector reviews the answer using retrieved evidence and produces three scores plus improvement feedback. If the review fails, the graph may request a single revision; an unresolved failure remains visible to the user.')
evidence('7','Prototype 2.d','Capture the actual CLI output showing research tool used, reflection metrics, total score and number of attempts. A screenshot from the same run can support multiple sections; do not duplicate nearly identical images.')
sub('Prototype testing and observations')
D.add_paragraph('Tests will include questions grounded in the indexed curriculum, questions outside the indexed scope, a fabricated-citation case and an invalid reflection-output case. Observations and measured results will be recorded following live execution.')
evidence('8','Testing','Capture a grounded Grade 6 Number Sense question, its answer with valid [S#] citations and the retrieved sources. State observed behaviour, not presumed accuracy.')
evidence('9','Testing','Capture an unrelated question and the model response. Verify whether the agent abstains, whether the reviewer approves that abstention, and whether the tool was called.')
heading('8. Conclusion and limitations')
D.add_paragraph('EduResearch AI is designed to demonstrate agent collaboration, document retrieval and answer review in the school education domain. The initial prototype source establishes the required modules, while live integration, evaluation, diagram completion and final reporting remain essential to establish practical results.')
heading('9. Assumptions and references')
D.add_paragraph('Assumptions: the source website remains publicly accessible; official Grade 6 Number Sense content is available in extractable HTML; the team has network access and a valid Groq credential; evaluation thresholds will be refined using actual results.')
D.add_paragraph('Ontario Ministry of Education. Mathematics, Grade 6: https://www.dcp.edu.gov.on.ca/en/curriculum/elementary-mathematics/grades/g6-math/strands')
D.add_paragraph('CrewAI. LLM and tool documentation: https://docs.crewai.com/en/concepts/tools')
D.add_paragraph('LangChain. LangGraph Graph API: https://docs.langchain.com/oss/python/langgraph/graph-api')
D.add_paragraph('Habayeb, M. COMP 248: Project Assignment V1 (course handout).')
D.add_page_break()

heading('Appendix 1 — Team meeting register')
D.add_paragraph('Meeting records are maintained separately and will be added here using the team’s actual dates, attendance, discussion items and assigned work.')
table(['Date / time','Attendees','Topics and decisions','Assigned work'],[
 ('','','',''),('','','',''),('','','',''),('','','',''),
])
footer=s.footer.paragraphs[0]
footer.alignment=WD_ALIGN_PARAGRAPH.RIGHT
footer.add_run('COMP 248 • TEAM 7 • WORKING REPORT').font.size=Pt(8)
D.save(OUTPUT)
print(OUTPUT)
