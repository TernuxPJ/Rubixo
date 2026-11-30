from typing import Union
import rubixo

class VotePoll:
    async def vote_poll(
            self: "rubixo.Client",
            poll_id: str,
            selection_index: Union[str, int],
    ) -> rubixo.types.Update:
        """
        Vote on a poll option.

        Args:
            poll_id (str): The ID of the poll.
            selection_index (Union[str, int]): The index of the option to vote for.

        Returns:
            rubixo.types.Update: The update indicating the success of the vote.
        """
        return await self.builder('votePoll',
                                  input={
                                      'poll_id': poll_id,
                                      'selection_index': int(selection_index),
                                  })
