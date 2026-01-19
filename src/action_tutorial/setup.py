from setuptools import find_packages, setup

package_name = 'action_tutorial'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='gen-dev-03',
    maintainer_email='gen-dev-03@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',
    extras_require={
        'test': [
            'pytest',
        ],
    },
    entry_points={
        'console_scripts': [
            'fibonacci_server = action_tutorial.fibonacci_server:main',
            'fibonacci_client = action_tutorial.fibonacci_client:main',
        ],
    },
)
