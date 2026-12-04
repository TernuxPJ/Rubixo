from setuptools import setup, find_packages

requirements = [
    'aiohttp',
    'pycryptodome',
    'aiofiles',
    'markdownify',
    'mutagen',
]

with open('README.md', encoding='UTF-8') as f:
    readme = f.read()

setup(
    name='rubixo',
    version='1.3.0',
    author='Muvixo',
    author_email='hyeaerserver@gmail.com',
    description='Rubixo — Fast, modern asynchronous Rubika API framework in Python for accounts, bots, and Rubino',
    keywords=['rubixo', 'rubika', 'bot', 'asyncio', 'python', 'rubino', 'fsm'],
    long_description=readme,
    python_requires='>=3.8',
    long_description_content_type='text/markdown',
    url='https://github.com/TernuxPJ/Rubixo',
    packages=find_packages(),
    exclude_package_data={'': ['*.pyc', '*__pycache__*']},
    install_requires=requirements,
    entry_points={'console_scripts': ['rubixo=rubixo.__main__:main']},
    extras_require={
        'cv': ['opencv-python'],
        'movie': ['numpy', 'moviepy', 'pillow'],
        'pil': ['pillow'],
        'rtc': ['aiortc'],
    },
    classifiers=[
        'Programming Language :: Python :: 3.8',
        'Programming Language :: Python :: 3.9',
        'Programming Language :: Python :: 3.10',
        'Programming Language :: Python :: 3.11',
        'Programming Language :: Python :: 3.12',
        'Programming Language :: Python :: 3.13',
        'License :: OSI Approved :: GNU Lesser General Public License v3 (LGPLv3)',
        'Topic :: Internet',
        'Topic :: Communications :: Chat',
        'Topic :: Software Development :: Libraries :: Python Modules',
    ],
)
