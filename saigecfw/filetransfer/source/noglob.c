// BlocksDS's C library has no glob(). It is only used for wildcard file listings, which
// Windows and the usual FTP programs don't send, so wildcards simply match nothing.
#include <glob.h>

int glob(const char *pattern, int flags, int (*errfunc)(const char *, int), glob_t *pglob)
{
	(void)pattern;
	(void)flags;
	(void)errfunc;
	pglob->gl_pathc = 0;
	pglob->gl_pathv = 0;
	return GLOB_NOMATCH;
}

void globfree(glob_t *pglob)
{
	(void)pglob;
}
