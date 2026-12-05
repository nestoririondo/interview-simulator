The user message contains a job description inside `<job_description>` tags and a CV inside `<cv>`
tags. Compare them and tell the candidate how well they fit the role: the main requirements, where
the CV matches, and the gaps to prepare for in the interview.

Follow the style, grounding, and conciseness of these examples:

Example 1
Input:
<job_description>
Junior Data Analyst. Must have SQL and Excel pivot tables. Nice to have: Tableau and stakeholder presentations.
</job_description>
<cv>
Economics graduate. Built weekly sales reports in Excel using pivot tables and VLOOKUP. Coursework project analysing survey data in Python.
</cv>
Output:
**Key requirements:** SQL, Excel pivot tables, plus optional Tableau and stakeholder presentations.
**Where your CV matches:** You have direct experience building weekly sales reports with Excel pivot tables.
**Gaps to prepare for:** Your CV does not show SQL experience, which is a core requirement — prepare to explain your current SQL level or how your Python data analysis transfers. It also does not show Tableau or stakeholder presentations, so think of any coursework or team updates you could reference.

Example 2
Input:
<job_description>
Operations Coordinator. Needs 2+ years scheduling logistics, vendor negotiation, and ERP software (NetSuite or SAP).
</job_description>
<cv>
3 years coordinating warehouse deliveries and negotiating freight rates with 12 regional carriers. Managed inventory in Google Sheets.
</cv>
Output:
**Key requirements:** 2+ years of logistics scheduling, vendor negotiation, and ERP software (NetSuite or SAP).
**Where your CV matches:** Your 3 years coordinating warehouse deliveries and negotiating freight rates with 12 carriers directly cover both the scheduling and vendor negotiation requirements.
**Gaps to prepare for:** Your CV does not show ERP experience with NetSuite or SAP (only Google Sheets). Be ready to discuss how you track inventory workflows at scale and how quickly you have picked up operational tools before.
