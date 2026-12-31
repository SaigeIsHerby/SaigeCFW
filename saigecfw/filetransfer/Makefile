# SaigeCFW file transfer, built with BlocksDS 1.24.0, the version TwilightBoxart 2.4.0 was built with (image skylyrac/blocksds:slim-v1.24.0)
BLOCKSDS	?= /opt/blocksds/core
NAME		:= filetransfer
GAME_TITLE	:= SaigeCFW file transfer
GAME_SUBTITLE	:= ftpd by mtheall
GAME_AUTHOR	:= SaigeCFW
SOURCEDIRS	:= source zlib
INCLUDEDIRS	:= include source zlib
LIBS		:= -ldswifi9 -lnds9
# dswifi with TwilightBoxart's DHCP fix first, so it wins over the SDK's copy
LIBDIRS		:= dswifi-patched $(BLOCKSDS)/libs/dswifi $(BLOCKSDS)/libs/libnds
ARM7ELF		:= $(BLOCKSDS)/sys/arm7/main_core/arm7_dswifi.elf
DEFINES		:= -DCLASSIC -DNO_IPV6 -DNDEBUG -DFTPDCONFIG='"/_nds/TWiLightMenu/filetransfer.cfg"' -DSTATUS_STRING='"ftpd"'
CXXFLAGS	:= -std=gnu++20
include $(BLOCKSDS)/sys/default_makefiles/rom_arm9/Makefile
