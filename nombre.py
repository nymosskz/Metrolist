f='.github/workflows/reusable-android-build.yml'
s=open(f).read()
a='      - name: Upload Android artifact\n'
assert s.count(a)==1 and 'Nombre HGZ' not in s
step='''      - name: Nombre HGZ
        run: |
          v=$(grep '^appVersion=' gradle.properties | cut -d= -f2)
          for f in dist/*.apk; do mv "$f" "dist/hgz-music${v%.0}.apk"; done

'''
open(f,'w').write(s.replace(a,step+a))
