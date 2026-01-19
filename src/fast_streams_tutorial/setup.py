import os
from glob import glob
from setuptools import find_packages, setup

package_name = 'fast_streams_tutorial'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        ('share/' + package_name + '/launch', glob('launch/*.launch.py')),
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
            'fast_publisher = fast_streams_tutorial.fast_publisher:main',
            'pipeline_node = fast_streams_tutorial.pipeline_node:main',
            'doubler_service = fast_streams_tutorial.doubler_service:main',
            'sync_pipeline = fast_streams_tutorial.sync_pipeline:main',
            # Exercise 5: Fusion Pipeline
            'validate_service = fast_streams_tutorial.validate_service:main',
            'process_service = fast_streams_tutorial.process_service:main',
            'enrich_service = fast_streams_tutorial.enrich_service:main',
            'fusion_pipeline = fast_streams_tutorial.fusion_pipeline:main',
            'sensor_publisher = fast_streams_tutorial.sensor_publisher:main',
        ],
    },
)
