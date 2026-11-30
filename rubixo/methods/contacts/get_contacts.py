import rubixo
from typing import Optional, Union

class GetContacts:
    async def get_contacts(
            self: "rubixo.Client",
            start_id: Optional[Union[str, int]] = None,
    ) -> rubixo.types.Update:
        """
        Get a list of contacts.

        Args:
            self ("rubixo.Client"): The rubixo client.
            start_id (Optional[Union[str, int]], optional): Start ID for pagination. Defaults to None.

        Returns:
            rubixo.types.Update: The result of the API call.
        """
        return await self.builder(name='getContacts', input={
            'start_id': str(start_id) if start_id else None
            })
