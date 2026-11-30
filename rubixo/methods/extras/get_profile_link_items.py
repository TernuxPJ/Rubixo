import rubixo

class GetProfileLinkItems:
    async def get_profile_link_items(
            self: "rubixo.Client",
            object_guid: str,
    ) -> rubixo.types.Update:
        """
        Get profile link items for a given object.

        Args:
            object_guid (str): The GUID of the object.

        Returns:
            rubixo.types.Update: The update containing information about profile link items.
        """
        return await self.builder('getProfileLinkItems', input=dict(object_guid=object_guid))
