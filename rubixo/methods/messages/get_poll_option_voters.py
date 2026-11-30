import rubixo
from typing import Union, Optional

class GetPollOptionVoters:
    """
    Provides a method to get voters for a specific poll option.

    Methods:
    - get_poll_option_voters: Get voters for a specific poll option.

    Attributes:
    - self (rubixo.Client): The rubixo client instance.
    """

    async def get_poll_option_voters(
            self: "rubixo.Client",
            poll_id: str,
            selection_index: Union[str, int],
            start_id: Optional[str] = None,
    ) -> rubixo.types.Update:
        """
        Get voters for a specific poll option.

        Parameters:
        - poll_id (str): The ID of the poll for which voters are requested.
        - selection_index (Union[str, int]): The index of the poll option for which voters are requested.
        - start_id (Optional[str]): The ID from which to start fetching voters. Defaults to None.

        Returns:
        - rubixo.types.Update: The voters for the specified poll option.
        """
        input = {'poll_id': poll_id,
                 'selection_index': selection_index,
                 'start_id': start_id,
                }

        return await self.builder(name='getPollOptionVoters', input=input)
