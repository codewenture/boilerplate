"""Base transformer — single item and paginated collection transformation."""


class Transformer:
    async def transform(self, model) -> dict:
        raise NotImplementedError

    async def item(self, model) -> dict:
        return await self.transform(model)

    async def collection(self, page: dict) -> dict:
        return {**page, "records": [await self.item(m) for m in page["records"]]}

    async def collection_list(self, models: list) -> list:
        return [await self.item(m) for m in models]
