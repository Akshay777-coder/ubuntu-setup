echo "# Change Background Color as Ubuntu
printf '\033]11;#300A24\007'
# printf '\033]111\007' default background

# Change Text Color to Ubuntu white
printf '\033]10;#FFFFFF\007'" >> ~/.bashrc
source ~/.bashrc

echo "script run successfully"
