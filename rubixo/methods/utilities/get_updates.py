import rubixo

class GetUpdates:
    async def get_updates(self: "rubixo.Client") -> "rubixo.types.Update":
        """
        Get updates from the server.

        Returns:
        - rubixo.types.Update: An Update object containing information about the updates.
        """

        while True:
            try:
                return await self.connection.get_updates()

            except Exception:
                pass