def score_strategy(dict_all: dict) -> dict:
    """根据策略的cagr,max_drawdown,sharpe_ratio,calmar_ratio,计算策略得分"""
    cagr_str = dict_all.get("cagr", "")
    cagr = float(cagr_str.strip("%")) / 100 if isinstance(cagr_str, str) and cagr_str.endswith("%") else 0  # 转为小数，如 0.0401
    max_drawdown_str = dict_all.get("max_drawdown", "")
    max_drawdown = float(max_drawdown_str.strip("%")) / 100 if isinstance(max_drawdown_str, str) and max_drawdown_str.endswith("%") else 0
    sharpe = float(dict_all.get("sharpe_ratio", "0"))
    calmar = float(dict_all.get("calmar_ratio", "0"))
    # 各项分数计算（大于满分线时设为满分）
    cagr_score = round(min(cagr / 0.2, 1.0) * 100, 2)
    sharpe_score = round(min(sharpe / 2, 1.0) * 100, 2)
    calmar_score = round(min(calmar / 3, 1.0) * 100, 2)
    maxdd_score = round(max(0, (0.3 - abs(max_drawdown)) / 0.3) * 100, 2)
    average_score = round((cagr_score + sharpe_score + calmar_score + maxdd_score) / 4, 2)
    dict_score = {
        "cagr_score": f"{cagr_score}",
        "sharpe_score": f"{sharpe}",
        "calmar_score": f"{calmar_score}",
        "maxdd_score": f"{maxdd_score}",
        "average_score": f"{average_score:.2f}",
    }
    return dict_score
