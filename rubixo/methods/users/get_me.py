import rubixo

class GetMe:
    """
    Provides a method to get information about the authenticated user.

    Methods:
    - get_me: Get information about the authenticated user.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_me(self: "rubixo.Client") -> "rubixo.types.Update":
        """
        Get information about the authenticated user.

        Returns:
        - Information about the authenticated user.
        """
        return await self.get_user_info()
