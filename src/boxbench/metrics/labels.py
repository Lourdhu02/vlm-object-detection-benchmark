from collections.abc import Mapping, Sequence


def normalise_label(label: str) -> str:
    return " ".join(label.strip().lower().split())


class ClassLookup:
    def __init__(
        self, class_names: Sequence[str], synonyms: Mapping[str, str] | None = None
    ) -> None:
        self.class_names = tuple(class_names)
        self._by_name = {normalise_label(name): name for name in class_names}
        for alias, target in (synonyms or {}).items():
            if target in class_names:
                self._by_name[normalise_label(alias)] = target

    def resolve(self, label: str) -> str | None:
        return self._by_name.get(normalise_label(label))
