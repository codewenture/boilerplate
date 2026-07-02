"""Account transformer — model → response dict."""

from core.utils.transformer import Transformer


class AccountTransformer(Transformer):
    async def transform(self, account) -> dict:
        return {
            "id": account.uid,
            "name": account.name,
            "username": account.username,
            "role": account.role.value,
            "active": account.active,
            "created_at": account.created_at,
            "updated_at": account.updated_at,
        }


account_transformer = AccountTransformer()
