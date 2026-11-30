from typing import Union
import rubixo

class GetMessagesByID:
    """
    Provides a method to retrieve messages by their IDs.

    Methods:
    - get_messages_by_id: Retrieve messages by their IDs.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_messages_by_id(
            self: "rubixo.Client",
            object_guid: str,
            message_ids: Union[str, list],
    ) -> rubixo.types.Update:
        """
        Retrieve messages by their IDs.

        Parameters:
        - object_guid (str): The GUID of the object to which the messages belong.
        - message_ids (Union[str, list]): The ID or list of IDs of the messages to retrieve.

        Returns:
        - rubixo.types.Update: The retrieved messages identified by their IDs.
        """
        if isinstance(message_ids, str):
            message_ids = [str(message_ids)]

        return await self.builder('getMessagesByID',
                                  input={
                                      'object_guid': object_guid,
                                      'message_ids': message_ids,
                                  })
