// Street card: plays the level's title card once at level start, then the level runs.
void main()
{
    if (getlocalvar("shown") == NULL())
    {
        setlocalvar("shown", 1);
        playgif("data/scenes/street.gif", 0, 0, 0);
    }
}
