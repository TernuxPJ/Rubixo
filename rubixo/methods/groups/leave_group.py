import rubixo

class LeaveGroup:
    async def leave_group(
            self: "rubixo.Client",
            group_guid: str,
    ) -> rubixo.types.Update:
        """
        Leave a group.

        Args:
        - group_guid (str): The GUID of the group.

        Returns:
        - rubixo.types.Update: Update object confirming the leave group action.
        """
        return await self.builder('leaveGroup', input={'group_guid': group_guid})
