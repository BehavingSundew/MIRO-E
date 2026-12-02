<h1>Documentation for the setup of <b>MIRO-E</b> robot as a <i>helper companion</i> for <i>visually impared people</i>.</h1>

The <b>python</b> version used is <b>3.8.12</b> which is managed by <i>pyenv</i>All the python packages are installed in the virtual environment `.venv` for the sake of modularity!

The following dependencies are required to be installed:
	```python
	pip3 install insightface onnxruntime opencv-python dlib face_recognition opencv-python numpy pyyaml rospkg ultralytics gTTS pydub
	```
`dlib.bin` requires `cmake`
`pydub` uses `ffmpeg` for <b>audio processing</b>

Run the following commands in seperate terminals for iniiating the process:-
	
	```bash
	roscore
	roslaunch video_stream_opencv camera.launch \
	video_stream_provider:=0 \
	camera_name:=miro \
	fps:=30 \
	width:=640 \
	height:=480
	python3 user_recognition.py
	```

This starts the installed ROS which will act as the brain of the simulation. Then we start the webcam (spoofing the video input so that instead of the video feed from the robot's eye cameras, we can use our webcam) for testing purpose.
<b>P.S</b>: The width & height of the video from the webcam has to be decreased to the optimum point where the computational load requirement is balanced with the resulting quality of the prediction!
Finally running the python script results in the frames from the video stream being processed and the model, <b>InsightFace</b> used to recognize whether the user is in the fov of the robot or not.

<h2>Setting up the communication between the laptop and Miro</h2>

<b>Step-1</b> Connect Miro with the MIROapp through bluetooth and carry out the following tasks:
	- Input the SSID and Password for the WiFi connection.
	- Setup a static IP
	- Restart the on-board computer and verify whether the showcased `IP Address`, the `Bridge` and the `ROS_MASTER_IP` is @ the correct IP.

*You can also use the command `sudo arp-scan -l` to confirm whether the workstation and the robot are on the same network!*

<b>Step-2</b> Update the `~/.bashrc` file with the following commands:
	
	```bash
	# The IP of your laptop (Find using 'hostname -I')
	export ROS_IP=[YOUR_LAPTOP_IP]

	# The IP of the MIRO-E robot
	export ROS_MASTER_URI=http://[MIRO_IP]:11311

	# The name of the robot (usually 'miro')
	export MIRO_ROBOT_NAME=miro
	```

Update the Shell `source ~/.bashrc`

<i>There might be a need to manually make some changes if the handshake fails;</i> since, the `ROS_MASTER_IP=localhost` parameter might cause issues with proper IP assignment!

Run the following commands:

	```bash
	unset ROS_MASTER_IP
	export ROS_IP=[YOUR_LAPTOP_IP]
	export ROS_MASTER_URI=http://[MIRO_IP]:11311
	```

<b>Step-3</b> Check whether MIRO's ROS master is reachable on the network layer by running the command `nc -zv 172.20.10.14 11311`

If the command returns <b>success</b>: by running `rostopic list` we are now able to see all the available topics of MIRO that we can subscribe to!

*Use the command `rosrun rqt_image_view rqt_image_view` to view the video feed reaching the workstation from the robot's cameras.*
<b>Make sure to run the commands in a new terminal (outside the venv environment</b>

Created a `requirements.txt` file using the command `pip freeze > requirements.txt`

<h2>Setting up the Audio Handler</h2>

Using google's text-to-speech library `gTTS` at the moment but will shift over to in-house alternatives!

We cannot upload the whole audio file at once to MIRO otherwise it's internal buffer will overflow causing audio to cut out or get distorted. To fix this we use `rospy.sleep(0.1)` in the <i>audio stream</i>.

*`Int16MultiArray` is sensitive to the `dtype`. Thus, we use `np.frombuffer(chunk, dtype=np.int16)` to ensure that the raw data from the WAV file is interpreted correctly as signed 16-bit integers.*
