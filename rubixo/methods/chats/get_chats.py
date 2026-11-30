import rubixo
from typing import Optional
from rubixo.types import Update

class GetChats:
    async def get_chats(
            self: "rubixo.Client",
            start_id: Optional[str]=None,
    ) -> Update:
        """
        Get a list of chats.

        Parameters:
        - start_id (Optional[str]): The ID to start from. If not provided, it starts from the
          beginning.

        Returns:
        rubixo.types.Update: The result of the API call, representing a list of chats.
        """
        return await self.builder(name='getChats', input={'start_id': start_id})
