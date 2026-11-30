import rubixo

class TerminateOtherSessions:
    async def terminate_other_sessions(
            self: "rubixo.Client",
    ) -> rubixo.types.Update:
        """
        Terminate other account sessions.

        Returns:
        - rubixo.types.Update: The updated user information after terminating the session.
        """
        return await self.builder('terminateOtherSessions')