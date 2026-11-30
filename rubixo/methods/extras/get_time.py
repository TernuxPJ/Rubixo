import rubixo

class GetTime:
    async def get_time(self: "rubixo.Client"):
        return await self.builder("getTime")