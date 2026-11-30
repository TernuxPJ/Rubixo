import rubixo

class GetMyGifSet:
    async def get_my_gif_set(
            self: "rubixo.Client"
    ) -> rubixo.types.Update:
        """
        Gets the user's personal GIF set.

        Returns:
            rubixo.types.Update: Information about the user's GIF set.
        """
        return await self.builder('getMyGifSet')
