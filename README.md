<h1 align="center">MixCoT-SQL</h1>

<p align="center">
  <strong>A User-Adaptive Text-to-SQL Framework Based on Mixed Chain-of-Thought and Result Reflection Refinement</strong>
</p>

<p align="center">
  Dingwei Liu · Yan Wang · Yuxuan Tian · Zhiqiang Zeng · Su Liu · Weipeng Zheng · Yufeng Xiao
</p>

<p align="center">
  Published at <strong>IEEE BigData 2025</strong> · Macau, China · pp. 6343–6352<br>
  <a href="https://ieeexplore.ieee.org/document/11400955">IEEE Xplore</a> ·
  <a href="https://doi.org/10.1109/BigData66926.2025.11400955">DOI</a> ·
  <a href="#setup">Setup</a> ·
  <a href="#evaluation">Evaluation</a> ·
  <a href="#citation">BibTeX</a> ·
  <a href="LICENSE">Apache 2.0</a>
</p>

**MixCoT-SQL** turns a natural-language question into a SQL query. It explores three ways to reason about the same question, compares the resulting queries, and uses feedback from SQLite to repair or regenerate the selected query.

![MixCoT-SQL generates candidates through decomposition, query planning and SQL-like reasoning, ranks them, then uses execution feedback to retry when needed.](docs/method.svg)

## How it works

Consider the question *Which customers placed at least three paid orders last month?* One reasoning path breaks the question into smaller tasks. Another plans the joins and filters. A third sketches the SQL clauses directly. The paths can produce different choices about when to filter payments or how to count orders.

1. **Prepare the schema.** The preprocessor reads table and column metadata, example values and foreign keys from the database.
2. **Generate candidates.** The generator runs the three [prompt templates](core/const.py) in parallel. A sentence encoder ranks candidates by cosine similarity to the question. The language model then compares pairs of candidates and votes on the best query.
3. **Execute and refine.** The refiner executes the selected query in SQLite. An error or an empty result can trigger a repair. If the issue persists, the generator can use feedback from the previous attempt in the next round.

The [paper](https://doi.org/10.1109/BigData66926.2025.11400955) reports experiments on Spider, BIRD and the enterprise dataset WT. This repository provides generation and evaluation scripts for **Spider** and **BIRD**. The WT data is not distributed here.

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
