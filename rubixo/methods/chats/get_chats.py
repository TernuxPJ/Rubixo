import rubixo
from typing import Optional
from rubixo.types import Update


class GetChats:
    async def get_chats(
        self: "rubixo.Client",
        start_id: Optional[str] = None,
        limit: Optional[int] = None,
    ) -> Update:
        """
        Get a list of chats.

        Parameters:
        - start_id (Optional[str]): The ID to start from. If not provided, starts from the beginning.
        - limit (Optional[int]): Optional client-side cap on the number of returned chats.

        Returns:
        rubixo.types.Update: The result of the API call, representing a list of chats.
        """
        result = await self.builder(name='getChats', input={'start_id': start_id})
        if limit is not None and limit >= 0 and isinstance(getattr(result, 'original_update', None), dict):
            chats = result.original_update.get('chats')
            if isinstance(chats, list):
                result.original_update['chats'] = chats[:limit]
        return result
