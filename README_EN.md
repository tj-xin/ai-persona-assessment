# Development and Preliminary Validation of an Assessment Instrument for AI Use Tendencies and Situational Judgment Knowledge Among University Students

[简体中文](README.md) | English

![Status](https://img.shields.io/badge/Status-Completed-2E8B57)
![Python](https://img.shields.io/badge/Python-Statistical%20Analysis-3776AB)
![R](https://img.shields.io/badge/R-Psychometrics-276DC3)
![Next.js](https://img.shields.io/badge/Next.js-Web%20Application-000000)
![Vercel](https://img.shields.io/badge/Vercel-Deployment-000000)
![Sample](https://img.shields.io/badge/Sample-N%20%3D%20205-64748B)
![Items](https://img.shields.io/badge/Assessment-29%20Items-64748B)

## 1. Project Overview

This project focuses on the use of generative artificial intelligence (GenAI) in higher education. It develops an assessment instrument designed to measure university students' AI use tendencies and situational judgment knowledge, followed by a preliminary evaluation of its psychometric properties.

The instrument combines self-report scales with situational judgment knowledge items to assess students' behavioral tendencies in AI collaboration, information verification, and ethical risk management, as well as their knowledge of appropriate responses to practical AI use scenarios.

The project encompasses the complete educational measurement workflow, including:

- Theoretical framework development
- Assessment instrument design
- Web-based assessment system development
- Data processing and quality control
- Psychometric and statistical analysis
- Data visualization
- Research report preparation

An interactive assessment website, **AI Persona**, was also developed to translate multidimensional assessment scores into accessible and personalized feedback.

## 2. Research Questions

- **RQ1:** Do the AI use tendency items demonstrate reasonable response distributions, item discrimination, and internal consistency?
- **RQ2:** Does the empirical factor structure support the proposed three-dimensional measurement framework?
- **RQ3:** How well do the situational judgment knowledge items perform in terms of difficulty, discrimination, and distractor effectiveness?
- **RQ4:** What is the relationship between AI use tendencies and situational judgment knowledge among university students?

An additional exploratory analysis investigates AI Persona profiles derived from the three continuous tendency dimensions.

## 3. Assessment Instrument

### 3.1 Measurement Framework

| Dimension | Construct | Items | Number of Items | Scoring |
|---|---|---|---:|---|
| D1 | AI Collaboration Proactivity | Q01–Q08 | 8 | Five-point Likert scale |
| D2 | AI Information Verification Tendency | Q09–Q16 | 8 | Five-point Likert scale |
| D3 | AI Ethical Risk Caution | Q17–Q24 | 8 | Five-point Likert scale |
| SJT | AI Situational Judgment Knowledge | Q25–Q29 | 5 | Dichotomous scoring |
| AC01 | Attention Check | AC01 | 1 | Pass/Fail |

The assessment consists of 29 scored items and one attention-check item, resulting in 30 items in the complete administration procedure.

Each AI use tendency dimension is scored by averaging its eight constituent items, with scores ranging from 1 to 5.

Situational judgment knowledge is measured using the total number of correct responses across five items, with scores ranging from 0 to 5.

The constructs are scored and interpreted separately rather than combined into a single overall AI literacy score.

### 3.2 AI Persona Framework

AI Persona profiles are generated from the three continuous tendency scores using the theoretical midpoint of the five-point scale as the classification threshold.

- **H (High):** Dimension score greater than 3.
- **L (Low):** Dimension score less than or equal to 3.

The combination of the three dimensions, ordered as D1, D2, and D3, produces eight predefined AI Persona profiles.

| Code | Persona | Original Chinese Name |
|---|---|---|
| HHH | Rational Navigator | 理性掌舵者 |
| HHL | Deep Explorer | 深度探索者 |
| HLH | Steady Creator | 稳健创造者 |
| HLL | Inspiration Seeker | 灵感驱动者 |
| LHH | Cautious Observer | 审慎观察者 |
| LHL | Independent Thinker | 独立思考者 |
| LLH | Boundary Guardian | 边界守护者 |
| LLL | Casual Explorer | 随性体验者 |

Situational judgment knowledge scores and attention-check results are not used in Persona classification.

AI Persona profiles are intended for descriptive feedback and exploratory profiling. They are not validated personality types, diagnostic categories, or proficiency levels.

## 4. AI Persona Web Application

AI Persona is an interactive web-based assessment application developed as part of this research project.

The application combines educational measurement with interactive interface design to provide users with personalized feedback on their AI use tendencies.

### 4.1 Key Features

- Immersive full-screen 3D particle animation
- Interactive, one-item-at-a-time assessment
- Five-point Likert-scale response interface
- Situational judgment knowledge questions
- Automated multidimensional scoring
- Rule-based AI Persona classification
- Personalized profile descriptions
- Diverging visual scales for the three tendency dimensions
- Responsive desktop and mobile interfaces

### 4.2 Technology Stack

| Component | Technology |
|---|---|
| Web Framework | Next.js |
| Programming Language | TypeScript |
| Frontend Library | React |
| Visual Effects | WebGL / 3D Particle Animation |
| Scoring Engine | Deterministic Rule-Based Scoring |
| Deployment Platform | Vercel |

The original research administration version supported online data collection, backend storage, and response export.

Following the completion of the data collection phase, the application was adapted into a standalone frontend demonstration that does not require a research database or backend data collection services.

Assessment scores and Persona profiles are generated using predefined scoring rules rather than dynamically generated large language model outputs.

Source code: [`website/`](website/)

## 5. Dataset and Quality Control

### 5.1 Dataset Overview

| Indicator | Value |
|---|---:|
| Initial Records | 226 |
| Number of Variables | 43 |
| Missing Values | 0 |
| Duplicate IDs | 0 |
| Invalid Responses | 0 |
| Failed Attention Checks | 21 |
| Final Analytical Sample | 205 |
| Retention Rate | 90.71% |

### 5.2 Data Processing Pipeline

```text
Initial Dataset
    |
    v
Data Completeness Check
    |
    v
Response Validity Check
    |
    v
Scoring Verification
    |
    v
Attention Check Screening
    |
    v
Final Analytical Dataset (N = 205)
```

The primary statistical analyses were conducted using 205 retained records. The full set of 226 records was used in selected sensitivity analyses.

Detailed information regarding data provenance, collection procedures, and the scope of interpretation is documented in the final research report.

Individual-level response data and processed analytical datasets are excluded from this repository for research data protection.

## 6. Statistical Methodology

The project integrates classical test theory, multivariate statistical analysis, psychometric modeling, and generalized linear models.

Python and R were used for statistical computation, independent result verification, and data visualization.

| Analysis Module | Statistical Methods |
|---|---|
| Data Cleaning and Descriptive Analysis | Data validation, scoring verification, descriptive statistics |
| Item Analysis | Response distributions, floor and ceiling effects, corrected item-total correlations |
| Reliability Analysis | Cronbach's alpha, McDonald's omega, ordinal alpha, Guttman's lambda-4, bootstrap confidence intervals |
| Internal Structure | Polychoric correlations, KMO, Bartlett's test, parallel analysis, EFA, CFA |
| Situational Judgment Knowledge | Item difficulty, corrected point-biserial correlations, discrimination indices, distractor analysis, KR-20 |
| Construct Relationships | Pearson correlation, Spearman correlation, ordinal logistic regression, proportional odds assumption testing |
| Persona Exploration | Threshold sensitivity analysis, K-means clustering, silhouette analysis, PCA, ARI, NMI |

Internal structure analyses incorporated polychoric correlation matrices to account for the ordinal nature of the self-report items.

Sensitivity analyses compared alternative factor extraction methods, rotation approaches, and model specifications.

Confirmatory factor analysis was conducted using weighted least squares mean and variance adjusted estimation (WLSMV), supplemented by independent approximate ordinal DWLS calculations in Python.

## 7. Key Findings

The following results are based on the final analytical sample of 205 records.

### 7.1 Distribution of AI Use Tendencies

| Dimension | Mean | Standard Deviation |
|---|---:|---:|
| AI Collaboration Proactivity | 4.268 | 0.649 |
| AI Information Verification Tendency | 4.005 | 0.779 |
| AI Ethical Risk Caution | 3.481 | 0.949 |

AI collaboration proactivity exhibited the highest mean score, while ethical risk caution demonstrated the greatest individual variability.

### 7.2 Item Quality and Internal Consistency

| Dimension | CITC Range | Cronbach's α | McDonald's ω |
|---|---|---:|---:|
| D1 | 0.419–0.658 | 0.828 | 0.831 |
| D2 | 0.592–0.691 | 0.867 | 0.870 |
| D3 | 0.597–0.695 | 0.879 | 0.880 |

Key findings:

- All 24 self-report items had corrected item-total correlations above 0.30.
- All three dimensions demonstrated good internal consistency.
- Removing any individual item did not improve the corresponding dimension's alpha or omega.
- Reliability estimates remained broadly consistent across alternative estimation methods and sample screening conditions.
- Substantial concentration at the upper end of the response scale indicates room for improvement in high-score discrimination.

### 7.3 Internal Structure Evidence

#### Exploratory Factor Analysis

| Indicator | Result |
|---|---:|
| Number of Retained Factors | 3 |
| Proportion of Total Variance Explained by Common Factors | 53.66% |
| Primary Loading Range | 0.564–0.809 |
| Maximum Absolute Cross-Loading | 0.151 |
| Items Consistent with the Proposed Structure | 24/24 |
| RMSR | 0.040 |

#### Confirmatory Factor Analysis

Estimation method: WLSMV.

| Model | CFI | TLI | RMSEA | SRMR |
|---|---:|---:|---:|---:|
| One-Factor Model | 0.402 | 0.345 | 0.172 | 0.224 |
| Orthogonal Three-Factor Model | 0.963 | 0.959 | 0.043 | 0.095 |
| Correlated Three-Factor Model | **0.984** | **0.983** | **0.028** | **0.068** |

Parallel analysis, exploratory factor analysis, and confirmatory factor analysis provided preliminary evidence supporting the proposed three-dimensional measurement framework.

However, EFA and CFA were conducted using the same analytical sample. These findings therefore do not constitute independent-sample validation.

### 7.4 Situational Judgment Knowledge

| Indicator | Result |
|---|---:|
| Number of Items | 5 |
| Proportion Correct Range | 0.420–0.546 |
| Corrected Point-Biserial Correlation Range | 0.576–0.691 |
| Upper-Lower Group Discrimination Range | 0.662–0.765 |
| Mean Total Score | 2.234 |
| Standard Deviation | 1.916 |
| KR-20 Reliability | 0.831 |

The five situational judgment knowledge items demonstrated moderate difficulty, good discrimination, and satisfactory internal consistency.

Distractor selection patterns were consistent with expectations.

Nevertheless, the limited number of items and the concentration of total scores at both extremes constrain measurement precision and differentiation at the ends of the score distribution.

### 7.5 Relationship Between AI Use Tendencies and Situational Judgment Knowledge

| Dimension | Pearson Correlation | Spearman Correlation |
|---|---:|---:|
| D1 | -0.0413 | -0.0301 |
| D2 | -0.0476 | -0.0147 |
| D3 | 0.0038 | 0.0018 |

Neither the correlation analyses nor the ordinal logistic regression identified statistically significant associations between the three AI use tendency dimensions and situational judgment knowledge scores.

These findings are consistent with the decision to score and interpret self-reported tendencies and situational judgment knowledge separately.

However, the absence of statistically significant associations does not establish complete independence between the constructs.

### 7.6 Exploratory AI Persona Analysis

#### Persona Distribution

| Persona | Frequency | Percentage |
|---|---:|---:|
| HHH | 118 | 57.56% |
| HHL | 47 | 22.93% |
| HLH | 15 | 7.32% |
| HLL | 14 | 6.83% |
| LHH | 5 | 2.44% |
| LHL | 6 | 2.93% |
| LLH | 0 | 0.00% |
| LLL | 0 | 0.00% |

#### Exploratory Clustering

| Indicator | Result |
|---|---:|
| Selected Number of Clusters | 3 |
| Silhouette Coefficient | 0.313 |
| Adjusted Rand Index (ARI) | 0.427 |
| Normalized Mutual Information (NMI) | 0.373 |

The exploratory clustering solution demonstrated partial correspondence with the predefined Persona classification.

Threshold sensitivity analysis further indicated that Persona assignments depend on the selected classification threshold.

The results support the use of AI Persona as a descriptive feedback mechanism rather than evidence of eight naturally occurring and stable population categories.

## 8. Project Structure

The complete local project is organized as follows:

```text
.
├── analysis/
│   ├── 01_data_cleaning/
│   ├── 02_item_reliability/
│   ├── 03_internal_structure/
│   ├── 04_sjt_relationship/
│   └── 05_persona_exploration/
│
├── data/                      # Local only
│   ├── raw/
│   └── processed/
│
├── docs/
├── literature/                # Local only
├── questionnaire/
├── reports/
├── website/
├── .gitignore
├── README.md
└── README_EN.md
```

| Directory | Description |
|---|---|
| `analysis/` | Statistical scripts, reviewed aggregate results, and visualizations |
| `data/` | Raw and processed individual-level datasets, excluded from version control |
| `docs/` | Research proposal, prospective score report, and website design documentation |
| `literature/` | Academic literature and theoretical reference materials, excluded from version control |
| `questionnaire/` | Assessment instrument and scoring guidelines |
| `reports/` | Final research report and project deliverables |
| `website/` | AI Persona web application source code |

## 9. Technical Environment and Reproducibility

### 9.1 Statistical Computing

**Python**

- NumPy
- pandas
- SciPy
- statsmodels
- scikit-learn
- factor-analyzer
- Matplotlib
- seaborn

**R**

- psych
- lavaan
- ggplot2
- dplyr
- tidyr

### 9.2 Analysis Workflow

The statistical analysis is organized into five sequential modules:

1. `analysis/01_data_cleaning/`
2. `analysis/02_item_reliability/`
3. `analysis/03_internal_structure/`
4. `analysis/04_sjt_relationship/`
5. `analysis/05_persona_exploration/`

Each module contains its corresponding statistical scripts and associated analytical outputs.

Before reproducing the analyses, configure the required Python or R environment and place authorized research datasets in the appropriate local directories.

Because individual-level research data are not distributed with this repository, full numerical reproduction requires authorized access to the corresponding datasets.

### 9.3 Running the Web Application Locally

Ensure that Node.js and npm are installed.

```bash
cd website
npm ci
npm run dev
```

Open the following address in your browser:

```text
http://localhost:3000
```

To create a production build:

```bash
npm run build
```

The standalone demonstration version does not require a research database.

## 10. Final Deliverables

The completed project includes:

- A three-dimensional framework for measuring AI use tendencies
- A structured assessment instrument and scoring guidelines
- A prospective score report
- An interactive AI Persona web application
- A data processing and quality control pipeline
- Statistical analysis scripts and visualizations
- Preliminary psychometric evaluation
- Exploratory user profiling
- A comprehensive final research report

### Final Research Report

**[View the Final Research Report](reports/)**

The report presents the research background, theoretical framework, instrument development, research methodology, statistical findings, discussion, and conclusions.

It follows APA 7th edition academic reporting conventions, with supplementary formatting requirements where appropriate.

## 11. Research Limitations

This project represents an initial stage of assessment instrument development and validation.

The primary limitations include:

- Limited sample size and representativeness
- Ceiling effects and upper-end score concentration in the self-report scales
- Potential social desirability and acquiescence response biases
- Use of the same analytical sample for EFA and CFA
- Limited situational judgment knowledge item coverage
- Concentration of knowledge scores at both extremes
- Lack of independent-sample validation and external behavioral criteria
- Sensitivity of Persona classifications to predefined thresholds

Future research may improve the instrument through item refinement, larger and more diverse samples, independent validation, and the incorporation of external behavioral evidence.

## 12. Research Ethics and Usage

This project was developed as part of a graduate-level educational measurement course.

It is intended for educational research, psychometric practice, assessment instrument development, and research demonstration.

Individual-level response data, processed analytical datasets, and copyrighted academic literature are not publicly distributed through this repository.

Research findings should be interpreted in accordance with the documented data provenance, research design, and intended scope of the assessment instrument.

AI Persona feedback is intended for formative assessment and exploratory profiling. It should not be used for personality diagnosis, high-stakes certification, or individual selection.

---

**Project Status: Completed**

Educational Measurement · Psychometrics · Applied Statistics · Generative AI · Web Development