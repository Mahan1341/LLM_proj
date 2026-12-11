from .agent import PREDICTION, RULES
from .validation import validate_prediction


def baseline(claim, blocks, ask, log):
    answer = ask(
        RULES + "\nFind supporting and limiting evidence in the complete article.\n" + PREDICTION,
        {"claim": claim, "blocks": blocks},
    )
    log("baseline", answer)
    return validate_prediction(answer, {block["bid"] for block in blocks})
