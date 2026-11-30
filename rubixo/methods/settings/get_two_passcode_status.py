import rubixo
from rubixo.types import Update

class GetTwoPasscodeStatus:
    """
    Provides a method to get the two-passcode status for the user.

    Methods:
    - get_two_passcode_status: Get the two-passcode status for the user.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_two_passcode_status(
            self: "rubixo.Client"
    ) -> Update:
        """
        Get the two-passcode status for the user.

        Returns:
        - rubixo.types.Update: The two-passcode status for the user.
        """
        return await self.builder('getTwoPasscodeStatus')  # type: ignore
