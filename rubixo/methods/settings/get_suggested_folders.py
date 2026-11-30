import rubixo
from rubixo.types import Update

class GetSuggestedFolders:
    """
    Provides a method to get the suggested folders for the user.

    Methods:
    - get_suggested_folders: Get the suggested folders for the user.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_suggested_folders(
            self: "rubixo.Client"
    ) -> Update:
        """
        Get the suggested folders for the user.

        Returns:
        - rubixo.types.Update: The suggested folders for the user.
        """
        return await self.builder('getSuggestedFolders')  # type: ignore
