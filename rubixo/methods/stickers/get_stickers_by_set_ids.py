from typing import Union
import rubixo

class GetStickersBySetIDs:
    """
    Provides a method to get stickers by set IDs.

    Methods:
    - get_stickers_by_set_ids: Get stickers by set IDs.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_stickers_by_set_ids(
            self: "rubixo.Client",
            sticker_set_ids: Union[str, list],
    ) -> rubixo.types.Update:
        """
        Get stickers by set IDs.

        Parameters:
        - sticker_set_ids (Union[str, list]): The sticker set ID or a list of sticker set IDs.

        Returns:
        - Stickers corresponding to the provided set IDs.
        """
        if isinstance(sticker_set_ids, str):
            sticker_set_ids = [str(sticker_set_ids)]

        return await self.builder(name='GetStickersBySetIDs',
                                  input={'sticker_set_ids': sticker_set_ids})