import rubixo
from rubixo.types import Update

class GetBlockedUsers:
    """
    Provides a method to get a list of blocked users.

    Methods:
    - get_blocked_users: Get a list of blocked users.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_blocked_users(
            self: "rubixo.Client"
    ) -> Update:
        """
        Get a list of blocked users.

        Returns:
        - rubixo.types.Update: List of blocked users.
        """
        return await self.builder('getBlockedUsers')  # type: ignore
