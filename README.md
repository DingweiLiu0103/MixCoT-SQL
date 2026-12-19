<h1 align="center">MixCoT-SQL</h1>

<p align="center">
  <strong>A User-Adaptive Text-to-SQL Framework Based on Mixed Chain-of-Thought and Result Reflection Refinement</strong>
</p>

<p align="center">
  Dingwei Liu · Yan Wang · Yuxuan Tian · Zhiqiang Zeng · Su Liu · Weipeng Zheng · Yufeng Xiao
</p>

<p align="center">
  <strong>IEEE BigData 2025</strong> · Macau, China · pp. 6343–6352
</p>

<p align="center">
  <a href="https://ieeexplore.ieee.org/document/11400955">Paper</a> ·
  <a href="#why-mix-reasoning-paths">Motivation</a> ·
  <a href="#method">Method</a> ·
  <a href="#results">Results</a> ·
  <a href="#setup">Setup</a> ·
  <a href="#evaluation">Evaluation</a> ·
  <a href="#citation">BibTeX</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

**Two SQL queries can agree on the wrong answer.** On BIRD-DEV, all three reasoning strategies succeeded on **49%** of the questions. On roughly **another 20%**, at least one strategy succeeded and at least one failed. MixCoT-SQL exploits that disagreement by generating structurally different queries, comparing them against the question, and using feedback to guide the next attempt.

![MixCoT-SQL framework. The Generator compares candidate queries, the Refiner repairs SQL after execution, and the Reflector feeds insights from failed attempts and user feedback into generation.](docs/framework.png)

<p align="center"><sub>Figure 2 from <a href="https://doi.org/10.1109/BigData66926.2025.11400955">Liu et al., IEEE BigData 2025</a> · <a href="docs/framework.png">View full resolution</a></sub></p>

## Why mix reasoning paths?

> Which school in Contra Costa County had the most test takers?

On this BIRD-DEV question, **Decompose** and **Execution-Plan** both joined `schools` to `satscores`. The identifiers in `schools.CDSCode` and `satscores.cds` used different formats. Both queries ran successfully and returned no rows.

The **SQL-like** path found the school name, county and test-taker count in `satscores` alone. It avoided the join and returned **Dougherty Valley High**. A vote over the three execution results would have favored the empty answer. MixCoT-SQL instead asks a model to compare the candidate queries in pairs against the original question.

<details>
<summary>Inspect the three SQL queries and their outputs · Figure 1</summary>

![BIRD-DEV question 22. Two paths return empty results after a join, while the single-table query finds Dougherty Valley High.](docs/bird-example.png)

[Source · Figure 1, pp. 6343–6344](https://doi.org/10.1109/BigData66926.2025.11400955)

</details>

## Method

| Component | Decision | How it works |
| --- | --- | --- |
| **Generator** | Which query best captures the question? | Three [prompt templates](core/const.py) decompose the task, express its logic as pseudocode, or plan database operations. The candidate with the most pairwise wins advances to execution. |
| **Refiner** | Can the current SQL be repaired? | The model examines execution errors or empty results alongside the schema and foreign keys, revises the query, and tries it again. |
| **Reflector** | What should the next attempt do differently? | The paper combines the failed query, execution history and user feedback into guidance for the next generation round. Repeated feedback can inform later choices through preference memory. |

For example, a database can flag an unknown column. If a user asks for “sales” and the query sums gross sales when the user meant net sales, the SQL may execute without error. User feedback can supply the missing distinction for a later attempt.

## Results

Execution accuracy (EX) measures how often the predicted and reference queries return matching results. [Tables II and IV of the paper](https://doi.org/10.1109/BigData66926.2025.11400955) give the scores and dataset sizes. All three methods below use **Qwen2.5-Coder-32B**. Scores are means over five runs.

| Method | BIRD-DEV · 1,534 questions | Spider-DEV · 1,034 questions | WT · 30 questions |
| --- | ---: | ---: | ---: |
| Qwen2.5-Coder-32B alone | 52.45% | 76.79% | 86.67% |
| MAC-SQL | 58.74% | 79.88% | 90.00% |
| **MixCoT-SQL** | **64.79%** | **89.90%** | **93.33%** |

### What changed when components were removed?

The largest loss came from removing multi-path generation. On the **Spider Extra** subset alone, execution accuracy fell from **77.7% to 51.2%**. The table shows the drop in percentage points from the full system, calculated from the rounded scores in Table V.

| Ablation | BIRD-DEV drop | Spider-DEV drop |
| --- | ---: | ---: |
| Remove multi-path generation | 9.0 | 11.8 |
| Remove the Refiner | 5.5 | 7.7 |
| Remove the Reflector | 5.5 | 2.9 |
| Replace the Reflector with a static knowledge graph | 2.3 | 1.2 |

**The first reflection round delivered most of the gain.** In Figure 3a, BIRD-DEV EX rose from 59.3% to 64.0% after one round and reached 64.8% after two. Figure 3b reports an average of 33.3 seconds per BIRD-DEV question for MixCoT-SQL and 30.44 seconds for MAC-SQL in the same study.

### Paper and public implementation

The numbers above come from the published experiments. Two details matter when comparing a local run with the paper.

- **Candidate budget.** The paper samples five queries per template, for 15 candidates. The public [Generator](core/agents.py) makes one generation request per template per round and ranks candidates with a sentence encoder before pairwise comparison.
- **Feedback source.** BIRD and Spider lack user interaction logs. The paper uses disagreement with reference results to simulate negative feedback. In this release, the [Refiner](core/agents.py) reacts to SQLite errors and empty results and passes its guidance back within the same question. The public scripts do not persist user preferences across questions.

The repository includes workflows for **BIRD** and **Spider**. WT is a private enterprise dataset evaluated on MySQL.

## Setup

Use **Python 3.10**, Conda and PowerShell. Start in the directory where you want to clone the repository. The BIRD evaluator currently builds database paths with Windows separators.

```powershell
git clone https://github.com/DingweiLiu0103/MixCoT-SQL.git
Set-Location MixCoT-SQL
conda create -n mixcot-sql python=3.10 -y
conda activate mixcot-sql
python -m pip install -r requirements.txt
python -m nltk.downloader punkt punkt_tab
```

### Model and data files

Download the [MetaSQL first-stage ranker](https://drive.google.com/file/d/1OulDBJEVcwkYkNRg6JVKKi5HpMI4TqUE/view) and extract its model files directly into `first-stage-ranker/`. The generator loads this directory at startup. It uses CUDA when available and falls back to CPU.

Download the development split for [BIRD](https://bird-bench.github.io/) or [Spider 1.0](https://yale-lily.github.io/spider). Only the dataset you plan to run is required. Keep each SQLite file in the subdirectory named after its database ID.

```text
MixCoT-SQL/
├── first-stage-ranker/
│   └── <extracted model files>
└── data/
    ├── bird/
    │   ├── dev.json
    │   ├── dev_tables.json
    │   ├── dev_gold.sql
    │   └── dev_databases/<db_id>/<db_id>.sqlite
    └── spider/
        ├── dev.json
        ├── tables.json
        ├── dev_gold.sql
        └── database/<db_id>/<db_id>.sqlite
```

### Model connection

[Model settings](core/api_config.py) use an OpenAI-compatible Chat Completions endpoint. Set the endpoint and model together, then enter a key issued for that provider. The example below uses the default DashScope settings and reads the key without saving it in shell history.

```powershell
$env:MIXCOT_BASE_URL = "https://dashscope.aliyuncs.com/compatible-mode/v1"
$env:MIXCOT_MODEL = "qwen2.5-coder-32b-instruct"
$env:MIXCOT_API_KEY = [System.Net.NetworkCredential]::new("", (Read-Host "API key" -AsSecureString)).Password
```

Generation starts with a connectivity request and can make several billable calls per question. Prompts may include database values. Use authorized data and keep local logs and credentials private. The evaluation commands below use local SQLite databases and saved predictions.

## Evaluation

Choose the workflow for your dataset and run it from the project root. Use a fresh output directory when changing models, prompts or datasets. Reusing a JSONL file resumes the run by skipping question IDs already present.

### BIRD

Generate predictions with the BIRD development set.

```powershell
python run.py `
  --dataset_name bird `
  --dataset_mode dev `
  --input_file data/bird/dev.json `
  --db_path data/bird/dev_databases `
  --tables_json_path data/bird/dev_tables.json `
  --output_file outputs/bird/run.jsonl `
  --log_file outputs/bird/log.txt
```

Check that `predict_dev.json` has one entry per development question before scoring. The evaluator cleans this file in place, compares the sets of rows returned by predicted and reference SQL, and reports execution accuracy by difficulty.

```powershell
python -m evaluation.evaluation_bird_ex `
  --predicted_sql_json_path outputs/bird/predict_dev.json `
  --ground_truth_sql_path data/bird/dev_gold.sql `
  --db_root_path data/bird/dev_databases `
  --diff_json_path data/bird/dev.json `
  --num_cpus 1
```

Per-question results are written to `outputs/bird/eval_result_dev.json`.

### Spider

Generate predictions in the order of the questions in `dev.json`.

```powershell
python run.py `
  --dataset_name spider `
  --dataset_mode dev `
  --input_file data/spider/dev.json `
  --db_path data/spider/database `
  --tables_json_path data/spider/tables.json `
  --output_file outputs/spider/run.jsonl `
  --log_file outputs/spider/log.txt
```

Check that the lines in `pred_dev.sql` match the order of `dev_gold.sql`, especially after resuming an interrupted run. Run the Spider evaluator in execution mode.

```powershell
python evaluation/evaluation_spider.py `
  --gold data/spider/dev_gold.sql `
  --pred outputs/spider/pred_dev.sql `
  --db data/spider/database `
  --table data/spider/tables.json `
  --etype exec
```

Per-question results are written to `outputs/spider/evaluation.json`.

## Code map

| Component | Source |
| --- | --- |
| Batch generation, resume logic and exports | [run.py](run.py) |
| Agent coordination | [core/chat_manager.py](core/chat_manager.py) |
| Schema preparation, SQL generation, ranking and refinement | [core/agents.py](core/agents.py) |
| Prompt templates and retry limits | [core/const.py](core/const.py) |
| Model configuration and request logging | [core/api_config.py](core/api_config.py) · [core/llm.py](core/llm.py) |
| Execution evaluation | [BIRD](evaluation/evaluation_bird_ex.py) · [Spider](evaluation/evaluation_spider.py) |

## Citation

If you use MixCoT-SQL in your research, please cite the [IEEE BigData 2025 paper](https://ieeexplore.ieee.org/document/11400955). Machine-readable metadata is available in [CITATION.cff](CITATION.cff).

```bibtex
@inproceedings{liu2025mixcotsql,
  author    = {Dingwei Liu and Yan Wang and Yuxuan Tian and Zhiqiang Zeng and
               Su Liu and Weipeng Zheng and Yufeng Xiao},
  title     = {{MixCoT-SQL}: A User-Adaptive {Text-to-SQL} Framework Based on
               Mixed Chain-of-Thought and Result Reflection Refinement},
  booktitle = {2025 IEEE International Conference on Big Data (BigData)},
  year      = {2025},
  pages     = {6343--6352},
  publisher = {IEEE},
  doi       = {10.1109/BigData66926.2025.11400955}
}
```

## License

The code is distributed under the [Apache License 2.0](LICENSE). The benchmark datasets and pretrained ranker remain subject to their respective terms.
