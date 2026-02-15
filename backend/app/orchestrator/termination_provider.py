"""
Termination Provider Interface
Abstracts cloud-provider specific termination actions.
"""

from loguru import logger

class TerminationProvider:
    """
    Base class for worker termination providers.
    Default implementation is a no-op (logs only).
    """
    
    def request_termination(self, worker_id: str):
        """
        Request that a specific worker VM be terminated.
        In local development, this just logs the request.
        """
        logger.warning(f"TERMINATION REQUESTED: Worker {worker_id} (No-op provider)")

# Global default provider
termination_provider = TerminationProvider()
