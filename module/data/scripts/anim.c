// Phase 6b animation scripts (original). Called from `@cmd` lines in the entity files.

// spawn helper: spawns the named model at x, z, height a and returns it
void spawn01(char name, float x, float z, float a)
{
	void vSpawn;
	clearspawnentry();
	setspawnentry("name", name);
	vSpawn = spawn();
	changeentityproperty(vSpawn, "position", x, z, a);
	return vSpawn;
}

// Knocks every enemy on screen down (bosses take a fixed share instead). Called by the Patrol entity at the flare frame.
void flares(int dmg)
{
	void self = getlocalvar("self");
	int n = openborvariant("ent_max");
	int i;
	for (i = 0; i < n; i++)
	{
		void e = getentity(i);
		if (getentityproperty(e, "exists") == 0) continue;
		if (getentityproperty(e, "type") != openborconstant("TYPE_ENEMY")) continue;
		if (getentityproperty(e, "health") <= 0) continue;
		int d = dmg;
		if (getentityproperty(e, "boss") == 1) d = 30;
		damageentity(e, self, d, 1, openborconstant("ATK_NORMAL"));
	}
}

// The car drives off once the officer is done.
void patrolgone()
{
	void self = getlocalvar("self");
	killentity(self);
}

// The Volunteer special: the fighter spawns the Patrol entity at the left of the screen.
void callpatrol()
{
	void self = getlocalvar("self");
	int x = openborvariant("xpos");
	int z = getentityproperty(self, "z");
	void p = spawn01("Patrol", x - 60, z, 0);
	changeentityproperty(p, "direction", 1);
}

// "Locals only!" bubble over a surfer.
void bubble()
{
	void self = getlocalvar("self");
	int x = getentityproperty(self, "x");
	int z = getentityproperty(self, "z");
	void b = spawn01("Bubble", x + 10, z, 0);
	changeentityproperty(b, "direction", 1);
}

// The Broker calls in two surfers, once, when his health is half gone.
void callin()
{
	void self = getlocalvar("self");
	if (getglobalvar("calledin") != NULL()) return;
	if (getentityproperty(self, "health") > getentityproperty(self, "maxhealth") / 2) return;
	setglobalvar("calledin", 1);
	int x = getentityproperty(self, "x");
	int z = getentityproperty(self, "z");
	spawn01("Surfer", x - 90, z, 0);
	spawn01("Surfer", x + 90, z, 0);
}
