import rubixo

class ResetContacts:
    async def reset_contacts(self: "rubixo.Client"):
        return await self.builder("resetContacts")