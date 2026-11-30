import rubixo

class DeleteNoAccessGroupChat:
    async def delete_no_access_group_chat(
            self: "rubixo.Client",
            group_guid: str,
    ) -> rubixo.types.Update:
        """
        Delete a group chat that has no access.

        Args:
        - group_guid (str): The GUID of the group.

        Returns:
        - rubixo.types.Update: The result of the API call.
        """
        return await self.builder('deleteNoAccessGroupChat',
                                  input={
                                      'group_guid': group_guid,
                                  })
