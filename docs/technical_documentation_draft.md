# Student Success Analytics — Technical Documentation Draft

## 1. Project overview

- **Assigned Domain:** Education
- **Scope:** This project is an end-to-end Business Intelligence and predictive analytics workflow using the Open University Learning Analytics Dataset (OULAD). It connects raw source data, SSIS ETL, a SQL Server analytical data warehouse, Power BI reporting, and a basic predictive model in a single documented workflow.

## 2. Business problem and questions

Students who fail or withdraw may benefit from support before the end of a course presentation. Across the 32,593 OULAD enrollments, 52.8% end in `Fail` (21.6%) or `Withdrawn` (31.2%). The primary business question is: **Which current enrollments show signs of risk early enough for an academic advisor to act?** The repository's existing business rule and ML notes propose an early-warning cutoff at day 28 and prioritize identifying students who fail or withdraw. The team should confirm the exact positive class and intervention definitions before final submission.

The decision supported is prioritization of advisor outreach and learning support. A risk score is a support signal for review, not a final judgment about a student.

### Key business questions

1. **Overall performance:** What are the overall pass, distinction, failure, and withdrawal rates across enrollments and unique students?
2. **Course and cohort differences:** Which modules, presentations, and demographic/prior-attempt segments exhibit higher failure or withdrawal rates?
3. **VLE engagement:** How is early and overall student engagement on the Virtual Learning Environment (`sum_click` and activity types) associated with final academic outcomes?
4. **Assessment patterns:** Which assessment types, missing submissions, scores, and submission timing patterns correlate with unsuccessful outcomes?
5. **Early warning (Day 28):** Can activity and enrollment attributes available on or before day 28 identify at-risk enrollments early enough for academic advisor intervention without data leakage?

## 3. Dataset and source

OULAD is a structured set of CSV tables describing seven selected Open University modules and their presentations, student enrollment and background, assessment activity, VLE resources, and student interactions with those resources. `data/raw/OULAD.names` is the source description bundled in the project. Its reference counts include 32,593 enrollments, 22 module presentations, 6,364 VLE resources, 206 assessments, 173,912 assessment records, and 10,655,280 VLE interaction records.

The local project copy has the seven complete files `courses.csv`, `assessments.csv`, `vle.csv`, `studentInfo.csv`, `studentRegistration.csv`, `studentAssessment.csv`, and `studentVle.csv` under `data/raw/`. The full activity file contains 10,655,280 rows and was profiled for missing values, date/click ranges, repeated rows/keys, and orphan enrollment/resource keys. Repeated activity rows require an agreed source-grain rule before any ETL deduplication.

## 4. Data model and analysis grain

The central enrollment key is `(code_module, code_presentation, id_student)`. Student records can repeat across modules or presentations, so `id_student` alone must not be used as the enrollment key. Assessment submissions and VLE interactions are lower-grain facts. See [the relationship map](relationships.md) and [the dictionary](data_dictionary.md) for field definitions and joins.

## 5. Data preparation notes

The source uses `?` to mark missing values in several columns. Convert this marker to SQL NULL before type conversion, preserve source values for traceability, and do not treat missing dates or scores as zero. Day values are relative to the start of each presentation. For `studentVle`, the full profile found repeated full rows and repeated proposed keys; agree the source grain with the ETL and warehouse owners before imposing uniqueness or deduplicating.

The project assignment specifies SSIS for ETL, SQL Server as the destination, and Power BI for reporting. Detailed transformations, staging tables, model relationships, DAX measures, and model evaluation should be completed by their respective owners and added here as those implementations are finalized.

## 6. Predictive analysis boundary

The team notes propose using `studentInfo.final_result` to define a candidate outcome, with `Fail` and `Withdrawn` considered at risk, and excluding events after day 28 from predictive features. This is a proposed project definition, not a conclusion from profiling. Validate labels, cutoff timing, feature availability, train/test design, and evaluation metrics with the ML owner before reporting results.

## 7. References and supporting documents

- Bundled dataset definition: [`data/raw/OULAD.names`](../data/raw/OULAD.names)
- Data quality measurements: [OULAD Data Profiling Report](data_profiling_report.md)
- Column meanings: [OULAD Data Dictionary](data_dictionary.md)
- Table joins and grain: [OULAD Relationship Map](relationships.md)
- Project assignment: [`PowerBI_Project_Description.pdf`](../PowerBI_Project_Description.pdf)
- Initial load reconciliation & ETL audit (BI-17): [Initial Load Audit Report](audit_reports/initial_load_audit.md)
- ETL & Data Warehouse chapter draft: [Chapter 3 — ETL Process & Data Warehouse Architecture](../05_Documentation_Report/Report_Drafts/Chapter_3_ETL_and_DataWarehouse.md)
- Machine Learning & Integration chapter draft (BI-35): [Chapter 5 — ML Methodology, Evaluation & Integration](Draft_Report_ML_Chapter.md)
- Expanded 4-chapter report draft (BI-29): [Student Success Analytics — Technical Report Draft v0.5](Draft_Report_v0.5.md)
