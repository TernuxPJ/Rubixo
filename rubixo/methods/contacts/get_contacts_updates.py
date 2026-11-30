from time import time
from typing import Optional, Union
import rubixo

class GetContactsUpdates:
    async def get_contacts_updates(
            self: "rubixo.Client",
            state: Optional[Union[str, int]] = round(time()) - 150,
    ) -> rubixo.types.Update:
        """
        Get updates related to contacts.

        Args:
            self (rubixo.Client): The rubixo client.
            state (Optional[Union[str, int]], optional):
                The state parameter to filter updates. Defaults to `round(time()) - 150`.

        Returns:
            rubixo.types.Update: The update related to contacts.
        """
        return await self.builder(name='getContactsUpdates',
                                  input={'state': int(state)})
