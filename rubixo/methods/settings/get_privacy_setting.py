import rubixo
from rubixo.types import Update

class GetPrivacySetting:
    """
    Provides a method to get the current user's privacy setting.

    Methods:
    - get_privacy_setting: Get the current user's privacy setting.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_privacy_setting(
            self: "rubixo.Client"
    ) -> Update:
        """
        Get the current user's privacy setting.

        Returns:
        - rubixo.types.Update: The current user's privacy setting.
        """
        return await self.builder('getPrivacySetting')  # type: ignore
