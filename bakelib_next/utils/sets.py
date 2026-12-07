def swap(values: set[str], old: str, new: str) -> set[str]:
    return (values - {old}) | {new} if old in values else values
