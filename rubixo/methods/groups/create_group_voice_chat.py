import rubixo

class CreateGroupVoiceChat:
    async def create_group_voice_chat(
            self: "rubixo.Client",
            group_guid: str,
    ) -> rubixo.types.Update:
        """
        Create a voice chat in a group.

        Args:
        - group_guid (str): The GUID of the group.

        Returns:
        - rubixo.types.Update: The result of the API call.
        """
        return await self.builder('createGroupVoiceChat',
                                  input={
                                      'chat_guid': group_guid,
                                  })
