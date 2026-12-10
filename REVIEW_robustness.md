# Robustness: claim equivalence review

Selection: first two and last two IDs in each paper (four per paper). Check each pair against the original claim. For P49 the reviewer is the P50 author, and vice versa. Do not approve a changed number, scope or comparison. The article-format variant changes whitespace only and retains all block IDs.

## P49_01

Original: Paraphrasing prompts on the MMLU-Pro dataset causes accuracy fluctuations of up to 10%.

Variant: On MMLU-Pro, rephrasing prompts leads to accuracy fluctuations of up to 10%.

## P49_02

Original: Reordering answer choices in the AGIEval dataset results in accuracy differences of up to 6.1%.

Variant: Changing the order of the answer options on AGIEval produces accuracy differences of up to 6.1%.

## P49_05

Original: Across all evaluated models, prediction consistency under prompt variations is higher on AGIEval than on MMLU-Pro.

Variant: For every model evaluated, changing prompts yields greater prediction consistency on AGIEval than on MMLU-Pro.

## P49_06

Original: In the non-greedy inference experiment on MMLU-Pro, Llama-3.1 8B has a consistency rate of 54.4%, despite an accuracy variation of only 2.32%.

Variant: During non-greedy inference on MMLU-Pro, Llama-3.1 8B shows a consistency rate of 54.4%, even though its accuracy varies by only 2.32%.

## 01

Original: Gemma-2 accuracy on ARC-Challenge varied less when evaluated using an LLM judge.

Variant: When an LLM judge was used for evaluation, Gemma-2 showed less variation in accuracy on ARC-Challenge.

## 02

Original: On ARC-Challenge, the ranking of the four open-source models became more consistent when evaluated using an LLM judge.

Variant: Using an LLM judge on ARC-Challenge made the rankings of the four open-source models more consistent.

## 05

Original: In the human annotation study, the proportion of questions with the same correctness assessment across all 12 templates was high.

Variant: A high proportion of questions in the human annotation study received identical correctness assessments across all 12 templates.

## 06

Original: Previously observed prompt sensitivity is largely explained by heuristic evaluation.

Variant: Heuristic evaluation accounts for much of the prompt sensitivity observed previously.

## Run

After actual cross-review, run `python run_robustness.py --confirm-p49 zhumabekov --confirm-p50 P49_author`. The IDs identify the actual reviewers, not the authors of the claims: `zhumabekov` = Жумабеков Даниал; `P49_author` = Владимир Гаранин. These command-line identifiers are retained for reproducibility. To generate unapproved drafts first: `python run_robustness.py --prepare-only`.
