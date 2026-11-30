import rubixo
from rubixo.types import Update

class GetMySessions:
    """
    Provides a method to get information about the current user's sessions.

    Methods:
    - get_my_sessions: Get information about the current user's sessions.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_my_sessions(
            self: "rubixo.Client"
    ) -> Update:
        """
        Get information about the current user's sessions.

        Returns:
        - rubixo.types.Update: Information about the user's sessions.
        """
        return await self.builder('getMySessions', input={})  # type: ignore
