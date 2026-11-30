import rubixo
from rubixo.types import Update

class DeleteFolder:
    """
    Provides a method to delete a folder.

    Methods:
    - delete_folder: Delete a folder.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def delete_folder(
            self: "rubixo.Client",
            folder_id: str,
    ) -> Update:
        """
        Delete a folder.

        Parameters:
        - folder_id (str): The ID of the folder to be deleted.

        Returns:
        - rubixo.types.Update: Result of the delete folder operation.
        """
        return await self.builder(name='deleteFolder',
                                  input={'folder_id': str(folder_id)})  # type: ignore
