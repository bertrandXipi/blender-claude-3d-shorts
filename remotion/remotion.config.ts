import {Config} from '@remotion/cli/config';

Config.setVideoImageFormat('jpeg');
Config.setConcurrency(2); // mémoire : le Mac a déjà saturé le 26/10
Config.setCodec('h264');
Config.setCrf(18);
